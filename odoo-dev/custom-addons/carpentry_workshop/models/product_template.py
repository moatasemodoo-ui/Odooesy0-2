from odoo import fields, models

from .order import CATEGORIES


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    carpentry_manufactured = fields.Boolean('يُصنَّع في المنجرة')
    carpentry_category = fields.Selection(CATEGORIES, 'تصنيف المنجرة')
