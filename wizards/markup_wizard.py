# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class MarkupWizard(models.TransientModel):
    _name = 'design_import.markup.wizard'
    _description = 'Apply Markup to Imported Lines'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True,
        ondelete='cascade',
    )
    markup_pct = fields.Float(
        string='Markup %',
        digits=(16, 2),
        help='Markup percentage applied to all imported line costs. e.g. 40 = 40%.',
    )
    line_ids = fields.One2many(
        'design_import.markup.wizard.line',
        'wizard_id',
        string='Preview',
    )

    # -------------------------------------------------------------------------
    # Default / onchange
    # -------------------------------------------------------------------------

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        params = self.env['ir.config_parameter'].sudo()
        try:
            default_markup = float(
                params.get_param('design_import.default_markup_pct', 0) or 0
            )
        except (ValueError, TypeError):
            default_markup = 0.0
        res['markup_pct'] = default_markup

        sale_order_id = self.env.context.get('default_sale_order_id')
        if sale_order_id:
            order = self.env['sale.order'].browse(sale_order_id)
            preview_lines = []
            for sol in order.order_line:
                computed = sol.import_cost * (1 + default_markup / 100.0)
                preview_lines.append((0, 0, {
                    'sol_id': sol.id,
                    'description': sol.name,
                    'import_cost': sol.import_cost,
                    'computed_price': computed,
                }))
            res['line_ids'] = preview_lines
        return res

    @api.onchange('markup_pct')
    def _onchange_markup_pct(self):
        for line in self.line_ids:
            line.computed_price = line.import_cost * (1 + self.markup_pct / 100.0)

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------

    def action_apply(self):
        self.ensure_one()
        has_purchase_price = 'purchase_price' in self.env['sale.order.line']._fields
        for line in self.line_ids:
            if line.sol_id:
                new_price = line.import_cost * (1 + self.markup_pct / 100.0)
                vals = {'price_unit': round(new_price, 2)}
                if has_purchase_price:
                    vals['purchase_price'] = line.import_cost
                line.sol_id.write(vals)
        return {'type': 'ir.actions.act_window_close'}

    def action_skip(self):
        return {'type': 'ir.actions.act_window_close'}


class MarkupWizardLine(models.TransientModel):
    _name = 'design_import.markup.wizard.line'
    _description = 'Markup Wizard Line Preview'

    wizard_id = fields.Many2one(
        'design_import.markup.wizard',
        string='Wizard',
        required=True,
        ondelete='cascade',
    )
    sol_id = fields.Many2one(
        'sale.order.line',
        string='Sales Order Line',
        ondelete='cascade',
    )
    description = fields.Char(string='Description', readonly=True)
    import_cost = fields.Float(string='Import Cost', digits='Product Price', readonly=True)
    computed_price = fields.Float(string='Computed Price', digits='Product Price')
