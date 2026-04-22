# -*- coding: utf-8 -*-
from odoo import models, fields


class SaleOrderLine(models.Model):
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
