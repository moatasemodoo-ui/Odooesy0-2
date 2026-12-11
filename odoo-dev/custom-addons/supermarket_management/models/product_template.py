# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    supermarket_shelf = fields.Char(
        string='Shelf / Aisle',
        help='Where this product sits in the store, e.g. '
             '“Aisle 3 — Shelf B”. Used by staff to find and '
             'restock products quickly.')
    supermarket_has_expiry = fields.Boolean(
        string='Has Expiry Date',
        help='When set, receiving this product from a supplier is '
             'blocked unless every received lot carries an '
             'expiration date.')
