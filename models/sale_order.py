# -*- coding: utf-8 -*-
from odoo import models, fields, _


class SaleOrder(models.Model):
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
