# -*- coding: utf-8 -*-
from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _prepare_import_line_vals(self, line_vals, line_data, product):
        """
        Inject Prefontaine-specific cabinet fields into the SO line values
        during a 2020 Design import.
        """
        line_vals = super()._prepare_import_line_vals(line_vals, line_data, product)

        dimensions = line_data.get('dimensions', {})
        resolved = line_data.get('resolved_features', {})

        assembly_raw = resolved.get('assembly_type', '')
        valid_assembly = {'assembled', 'rta'}
        assembly_type = assembly_raw if assembly_raw in valid_assembly else False

        line_vals.update({
            'width': dimensions.get('width', 0.0),
            'height': dimensions.get('height', 0.0),
            'depth': dimensions.get('depth', 0.0),
            'door_style': resolved.get('door_style', ''),
            'finish_color': resolved.get('finish_color', ''),
            'species': resolved.get('species', ''),
            'assembly_type': assembly_type,
            'hinge': line_data.get('hinge', ''),
        })
        return line_vals
