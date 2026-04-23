# -*- coding: utf-8 -*-
import base64
import logging

import requests

from odoo import models, fields, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    xml_file = fields.Binary(
        string='Design XML File',
        attachment=True,
        help='Upload the XML export from 2020 Design / Cyncly Design Flex.',
    )
    xml_filename = fields.Char(string='XML Filename')

    additional_item_ids = fields.One2many(
        'design_import.additional.item',
        'order_id',
        string='Additional Items',
        copy=True,
    )

    # -------------------------------------------------------------------------
    # Button actions
    # -------------------------------------------------------------------------

    def action_import_from_design(self):
        self.ensure_one()

        if not self.xml_file:
            raise UserError(_("Please upload an XML file before importing."))

        filename = self.xml_filename or ''
        if filename and not filename.lower().endswith('.xml'):
            raise UserError(_(
                "The uploaded file could not be parsed. "
                "Please export again from 2020 Design."
            ))

        if self.order_line:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'design_import.confirm.replace.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {'default_sale_order_id': self.id},
            }

        return self._do_import()

    def action_recalculate_prices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'design_import.markup.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }

    # -------------------------------------------------------------------------
    # Import logic
    # -------------------------------------------------------------------------

    def _do_import(self):
        self.ensure_one()

        params = self.env['ir.config_parameter'].sudo()

        api_endpoint = params.get_param('design_import.api_endpoint', '').rstrip('/')
        if not api_endpoint:
            raise UserError(_(
                "Import API endpoint is not configured. "
                "Go to Settings → 2020 Design Import and enter the API Endpoint."
            ))

        api_key = params.get_param('design_import.api_key', '')
        if not api_key:
            raise UserError(_(
                "Import API key is not configured. "
                "Go to Settings → 2020 Design Import and paste your API Key."
            ))

        xml_bytes = base64.b64decode(self.xml_file)
        filename = self.xml_filename or 'design.xml'

        try:
            response = requests.post(
                f"{api_endpoint}/parse",
                headers={'Authorization': f'Bearer {api_key}'},
                files={'file': (filename, xml_bytes, 'application/xml')},
                timeout=30,
            )
        except requests.exceptions.Timeout:
            raise UserError(_(
                "Unable to reach the import service. Please try again or contact support."
            ))
        except requests.exceptions.ConnectionError:
            raise UserError(_(
                "Unable to reach the import service. Please try again or contact support."
            ))

        if response.status_code != 200:
            try:
                error_msg = response.json().get('error', '')
            except (ValueError, KeyError):
                error_msg = ''
            raise UserError(
                error_msg
                or _("Unable to reach the import service. Please try again or contact support.")
            )

        try:
            data = response.json()
        except ValueError:
            raise UserError(_(
                "The uploaded file could not be parsed. "
                "Please export again from 2020 Design."
            ))

        self._process_import_response(data)

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'design_import.markup.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sale_order_id': self.id},
        }

    def _process_import_response(self, data):
        self.ensure_one()

        order_info = data.get('order_info', {})
        lines_data = data.get('lines', [])

        note_parts = []
        if order_info.get('project_name'):
            note_parts.append(f"Project: {order_info['project_name']}")
        if order_info.get('catalog_name'):
            note_parts.append(f"Catalog: {order_info['catalog_name']}")
        if note_parts:
            self.note = '\n'.join(note_parts)

        self.order_line.unlink()

        params = self.env['ir.config_parameter'].sudo()
        autocreate_categ_id = int(params.get_param('design_import.autocreate_category_id', 0) or 0)
        try:
            default_markup = float(params.get_param('design_import.default_markup_pct', 0) or 0)
        except (ValueError, TypeError):
            default_markup = 0.0

        # Partner discount (set by design_flex_discount_id if rigel_production_flow is installed)
        discount_pct = 0.0
        if 'design_flex_discount_id' in self.env['res.partner']._fields:
            discount_pct = self.partner_id.design_flex_discount_id.percentage or 0.0

        unmatched_codes = []
        SolModel = self.env['sale.order.line']
        ProductModel = self.env['product.product']
        UomModel = self.env['uom.uom']

        for line_data in lines_data:
            manuf_code = (line_data.get('manuf_code') or '').strip()
            description = line_data.get('description', '')
            qty = line_data.get('qty', 1)
            cost_price = float(line_data.get('cost_price') or 0.0)
            uom_name = line_data.get('uom', '')

            # Apply partner discount to get dealer cost
            dealer_cost = round(cost_price * (1 - discount_pct / 100.0), 4)

            product = ProductModel.search(
                [('default_code', '=', manuf_code)], limit=1
            ) if manuf_code else ProductModel

            if not product and manuf_code:
                categ_id = autocreate_categ_id or self.env.ref('product.product_category_all').id
                product = ProductModel.create({
                    'default_code': manuf_code,
                    'name': description or manuf_code,
                    'categ_id': categ_id,
                    'type': 'consu',
                })
                unmatched_codes.append(manuf_code)

            if not product:
                continue

            uom_id = product.uom_id.id
            if uom_name:
                uom = UomModel.search([('name', 'ilike', uom_name)], limit=1)
                if uom:
                    uom_id = uom.id

            assembly_raw = line_data.get('assembly_type', '')
            assembly_type = assembly_raw if assembly_raw in ('assembled', 'rta') else False

            line_vals = {
                'order_id': self.id,
                'product_id': product.id,
                'product_uom_qty': qty,
                'product_uom': uom_id,
                'name': description or product.name,
                'price_unit': round(dealer_cost * (1 + default_markup / 100.0), 2),
                'import_cost': dealer_cost,
                'cabinet_code': manuf_code,
                'is_customization': bool(line_data.get('is_customization')),
                'width': line_data.get('width', 0.0),
                'height': line_data.get('height', 0.0),
                'depth': line_data.get('depth', 0.0),
                'door_style': line_data.get('door_style', ''),
                'finish_color': line_data.get('finish_color', ''),
                'species': line_data.get('species', ''),
                'assembly_type': assembly_type,
                'hinge': line_data.get('hinge', ''),
            }

            # purchase_price is added by sale_margin — only set if available
            if 'purchase_price' in SolModel._fields:
                line_vals['purchase_price'] = dealer_cost

            SolModel.create(line_vals)

        msg_parts = [_(
            "Imported %d line(s) from 2020 Design (file: %s).",
            len(lines_data),
            self.xml_filename or 'unknown',
        )]
        if unmatched_codes:
            msg_parts.append(_(
                "Auto-created %d new product(s): %s.",
                len(unmatched_codes),
                ', '.join(unmatched_codes),
            ))
        self.message_post(body=' '.join(str(p) for p in msg_parts))

        if self.additional_item_ids:
            self._append_additional_items()

    def _append_additional_items(self):
        SolModel = self.env['sale.order.line']
        max_sequence = max(self.order_line.mapped('sequence') or [0])
        section_sequence = max_sequence + 100

        SolModel.create({
            'order_id': self.id,
            'display_type': 'line_section',
            'name': _('Additional Items'),
            'sequence': section_sequence,
        })

        for idx, item in enumerate(self.additional_item_ids.sorted('sequence')):
            SolModel.create({
                'order_id': self.id,
                'product_id': item.product_id.id,
                'name': item.description or item.product_id.name,
                'product_uom_qty': item.quantity,
                'product_uom': item.product_id.uom_id.id,
                'price_unit': item.product_id.lst_price,
                'sequence': section_sequence + ((idx + 1) * 5),
            })

    _inherit = 'sale.order'

    additional_item_ids = fields.One2many(
        'design_import.additional.item',
        'order_id',
        string='Additional Items',
        copy=True,
    )

    def _prepare_import_line_vals(self, line_vals, line_data, product):
        """
        Inject cabinet dimension/spec fields into the SO line values
        during a 2020 Design import.
        """
        line_vals = super()._prepare_import_line_vals(line_vals, line_data, product)

        assembly_raw = line_data.get('assembly_type', '')
        valid_assembly = {'assembled', 'rta'}
        assembly_type = assembly_raw if assembly_raw in valid_assembly else False

        line_vals.update({
            'width': line_data.get('width', 0.0),
            'height': line_data.get('height', 0.0),
            'depth': line_data.get('depth', 0.0),
            'door_style': line_data.get('door_style', ''),
            'finish_color': line_data.get('finish_color', ''),
            'species': line_data.get('species', ''),
            'assembly_type': assembly_type,
            'hinge': line_data.get('hinge', ''),
        })
        return line_vals

    def _after_import_response(self, data):
        """Append stored additional items as a section at the bottom of the SO."""
        super()._after_import_response(data)
        if self.additional_item_ids:
            self._append_additional_items()

    def _append_additional_items(self):
        SolModel = self.env['sale.order.line']
        max_sequence = max(self.order_line.mapped('sequence') or [0])
        section_sequence = max_sequence + 100

        SolModel.create({
            'order_id': self.id,
            'display_type': 'line_section',
            'name': _('Additional Items'),
            'sequence': section_sequence,
        })

        for idx, item in enumerate(self.additional_item_ids.sorted('sequence')):
            SolModel.create({
                'order_id': self.id,
                'product_id': item.product_id.id,
                'name': item.description or item.product_id.name,
                'product_uom_qty': item.quantity,
                'product_uom': item.product_id.uom_id.id,
                'price_unit': item.product_id.lst_price,
                'sequence': section_sequence + ((idx + 1) * 5),
            })
