# -*- coding: utf-8 -*-
from odoo import models, fields, api


class DesignImportAdditionalItem(models.Model):
    _name = 'design_import.additional.item'
    _description = 'Additional Item for 2020 Design Import'
    _order = 'sequence, id'

    order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(default=10)
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True,
        domain=[('sale_ok', '=', True)],
    )
    description = fields.Char(
        string='Description',
        help='Optional description override. Defaults to the product name on the SO line.',
    )
    quantity = fields.Float(
        string='Quantity',
        default=1.0,
        digits='Product Unit of Measure',
    )
    uom_id = fields.Many2one(
        related='product_id.uom_id',
        string='UoM',
        readonly=True,
    )
    list_price = fields.Float(
        related='product_id.lst_price',
        string='List Price',
        readonly=True,
        digits='Product Price',
    )
    estimated_subtotal = fields.Float(
        string='Estimated Subtotal',
        compute='_compute_estimated_subtotal',
        digits='Product Price',
        readonly=True,
    )
    notes = fields.Text(string='Notes')

    @api.depends('quantity', 'list_price')
    def _compute_estimated_subtotal(self):
        for rec in self:
            rec.estimated_subtotal = rec.quantity * rec.list_price
