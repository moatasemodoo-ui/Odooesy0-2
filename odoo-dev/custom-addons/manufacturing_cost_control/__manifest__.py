{
    "name": "Manufacturing Cost Control",
    "version": "19.0.1.1.0",
    "category": "Manufacturing/Manufacturing",
    "summary": "Manufacturing cost analysis, actual labor, material variance and valuation audit",
    "description": '''
Manufacturing Cost Control for Odoo 19 Community.
Adds non-posting analytical cost controls for multi-level manufacturing:
actual and standard work-center labor, material valuation analysis,
scrap and unbuild analysis, and manufacturing cost reports.
This module does not create accounting entries or alter stock valuation.

Maintained OdooESY fork (19.0.1.1.0), original delivery by "Custom":
Odoo 19 audit applied: direct field access; all valuation reads
re-pointed from stock.valuation.layer (removed in Odoo 19 — the
shipped code would raise KeyError) to stock.move.value; the scrap
valuation now reads the scrap's real moves (it was permanently
0.0 against a field Odoo 19 does not have); unbuild returned
material computed from the unbuild's own return moves instead of
a hardcoded 0.0; the analysis form's invalid standalone label
fixed; cost summary added to the standard MO and WO forms; full
Arabic translations; automated test suite executing the README
UAT checklist.
    ''',
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["mrp", "stock", "account"],
    "data": [
        "security/ir.model.access.csv",
        "views/manufacturing_cost_views.xml",
        "views/manufacturing_cost_menus.xml",
        "views/manufacturing_cost_form_inherits.xml",
    ],
    "installable": True,
    "application": True,
}
