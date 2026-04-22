# -*- coding: utf-8 -*-
{
    'name': 'Rigel Dealer App',
    'summary': 'Dealer-facing 2020 Design import extension',
    'description': """
        Customer module for Rigel dealer partners.

        Extends design_import_core to add cabinet dimension and specification
        fields to Sales Order lines, sourced directly from the 2020 Design XML
        via the Rigel-hosted parsing API.

        Fields added to sale.order.line:
          - width, height, depth (float, inches)
          - door_style, finish_color, species, hinge (char)
          - assembly_type (selection: assembled / rta)

        Also overrides _prepare_import_line_vals() on sale.order to populate
        these fields automatically during import.
    """,
    'version': '18.0.1.0.0',
    'category': 'Sales',
    'author': 'Rigel Cabinetry',
    'license': 'OPL-1',
    'depends': ['design_import_core', 'sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': True,
    'assets': {
        'web.assets_backend': [
            'rigel_dealer_app/static/src/css/customization_rows.css',
        ],
    },
}
