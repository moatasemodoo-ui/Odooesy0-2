# -*- coding: utf-8 -*-
from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        self._check_supermarket_expiry_required()
        return super().button_validate()

    def _check_supermarket_expiry_required(self):
        """Block supplier receipts of expiry-flagged products whose
        received lots are missing or carry no expiration date.

        Only incoming pickings are checked, and only move lines that
        are actually being received (quantity > 0); every other
        picking and product is left completely untouched.
        """
        for picking in self:
            if picking.picking_type_id.code != 'incoming':
                continue
            missing = set()
            for line in picking.move_line_ids:
                if not line.quantity:
                    continue
                if not line.product_id.product_tmpl_id \
                        .supermarket_has_expiry:
                    continue
                if not line.lot_id or not line.lot_id.expiration_date:
                    missing.add(line.product_id.display_name)
            if missing:
                raise UserError(_(
                    'Receiving is blocked: the following products are '
                    'marked as having an expiry date, but a received '
                    'lot is missing or has no expiration date: %s. '
                    'Set the expiration date on the lot and try again.'
                ) % ', '.join(sorted(missing)))
