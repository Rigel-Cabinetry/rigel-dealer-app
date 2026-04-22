# -*- coding: utf-8 -*-
from odoo import models, fields


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # --- Import fields (from design_import_core, now owned by dealer app) ---
    cabinet_code = fields.Char(
        string='Cabinet Code',
        help='Manufacturer code from 2020 Design (<ManufCode>).',
    )
    import_cost = fields.Float(
        string='Import Cost',
        digits='Product Price',
        help='Dealer cost at time of import. Used by the Markup Wizard.',
    )
    is_customization = fields.Boolean(
        string='Customization',
        default=False,
        help='True if this line is a modification/attachment linked to a parent cabinet.',
    )

    # --- Cabinet specification fields ---
    width = fields.Float(string='Width', digits=(16, 4))
    height = fields.Float(string='Height', digits=(16, 4))
    depth = fields.Float(string='Depth', digits=(16, 4))
    door_style = fields.Char(string='Door Style')
    finish_color = fields.Char(string='Finish Color')
    species = fields.Char(string='Species')
    hinge = fields.Char(string='Hinge')
    assembly_type = fields.Selection(
        [('assembled', 'Assembled'), ('rta', 'RTA')],
        string='Assembly Type',
    )
    _inherit = 'sale.order.line'

    # Dimensions (inches, from 2020 Design XML <Var Type="Dim"> elements)
    width = fields.Float(string='Width (in)', digits=(6, 4))
    height = fields.Float(string='Height (in)', digits=(6, 4))
    depth = fields.Float(string='Depth (in)', digits=(6, 4))

    # Cabinet specifications (from feature set / item elements)
    door_style = fields.Char(string='Door Style')
    finish_color = fields.Char(string='Finish Color')
    species = fields.Char(string='Species')
    assembly_type = fields.Selection(
        selection=[
            ('assembled', 'Assembled'),
            ('rta', 'RTA'),
        ],
        string='Assembly Type',
    )
    hinge = fields.Char(string='Hinge')
