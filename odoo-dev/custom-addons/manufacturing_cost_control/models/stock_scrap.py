# -*- coding: utf-8 -*-
# Part of Manufacturing Cost Control (maintained OdooESY fork, 19.0.1.1.0).
# Odoo 19 BUG FIXES vs the shipped source: (1) Odoo 19's
# ``stock.scrap`` has NO ``move_id`` field — its moves live in
# ``move_ids`` (One2many via stock.move.scrap_id); the original
# defensive getattr(..., "move_id", False) silently stayed False
# forever, so the scrap valuation was permanently 0.0.  (2) Odoo 19
# has no ``stock.valuation.layer`` model — valuation lives on
# ``stock.move.value``.  The compute now sums the valuation of the
# scrap's own done moves — the authoritative source.
from odoo import fields, models


class StockScrap(models.Model):
    _inherit = "stock.scrap"

    mcc_production_id = fields.Many2one(
        "mrp.production", string="Related Manufacturing Order",
        help="Optional analytical link to the manufacturing order that caused this scrap.",
    )
    mcc_scrap_valuation = fields.Monetary(
        string="Scrap Stock Valuation", compute="_compute_mcc_scrap_valuation",
        currency_field="mcc_currency_id",
    )
    mcc_currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", readonly=True,
    )

    def _compute_mcc_scrap_valuation(self):
        for scrap in self:
            moves = scrap.move_ids.filtered(lambda m: m.state == "done")
            scrap.mcc_scrap_valuation = abs(sum(moves.mapped("value")))
