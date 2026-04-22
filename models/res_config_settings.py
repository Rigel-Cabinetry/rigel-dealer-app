# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    design_import_api_endpoint = fields.Char(
        string='API Endpoint',
        help=(
            'Base URL of the 2020 Design XML parsing API hosted on Rigel\'s Odoo instance. '
            'No trailing slash. Example: https://rigel.odoo.sh/api/design_import. '
            'Also settable via ir.config_parameter key: design_import.api_endpoint'
        ),
    )
    design_import_api_key = fields.Char(
        string='API Key',
        help=(
            'Bearer token issued by Rigel for this dealer. '
            'Sent with every parse request. '
            'Also settable via ir.config_parameter key: design_import.api_key'
        ),
    )
    design_import_autocreate_category_id = fields.Many2one(
        'product.category',
        string='Auto-create Product Category',
        help=(
            'Products automatically created from unmatched import codes '
            'are placed in this category.'
        ),
    )
    design_import_default_markup_pct = fields.Float(
        string='Default Markup %',
        help='Pre-filled markup percentage in the Markup Wizard; user can override per import.',
    )

    def set_values(self):
        super().set_values()
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('design_import.api_endpoint', self.design_import_api_endpoint or '')
        params.set_param('design_import.api_key', self.design_import_api_key or '')
        params.set_param(
            'design_import.autocreate_category_id',
            self.design_import_autocreate_category_id.id or 0,
        )
        params.set_param('design_import.default_markup_pct', self.design_import_default_markup_pct)

    @api.model
    def get_values(self):
        res = super().get_values()
        params = self.env['ir.config_parameter'].sudo()

        res['design_import_api_endpoint'] = params.get_param('design_import.api_endpoint', '')
        res['design_import_api_key'] = params.get_param('design_import.api_key', '')

        categ_id = int(params.get_param('design_import.autocreate_category_id', 0) or 0)
        res['design_import_autocreate_category_id'] = categ_id or False

        try:
            markup = float(params.get_param('design_import.default_markup_pct', 0) or 0)
        except (ValueError, TypeError):
            markup = 0.0
        res['design_import_default_markup_pct'] = markup

        return res
