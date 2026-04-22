# -*- coding: utf-8 -*-
from odoo import models, fields


class ConfirmReplaceWizard(models.TransientModel):
    _name = 'design_import.confirm.replace.wizard'
    _description = 'Confirm Replacement of Existing Sales Order Lines'

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True,
        ondelete='cascade',
    )

    def action_confirm(self):
        self.ensure_one()
        return self.sale_order_id._do_import()
