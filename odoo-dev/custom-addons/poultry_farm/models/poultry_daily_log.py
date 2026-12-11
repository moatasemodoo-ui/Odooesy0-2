# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PoultryDailyLog(models.Model):
    _name = 'poultry.daily.log'
    _description = 'Poultry Daily Log'
    _order = 'date desc, id desc'

    _log_date_unique = models.Constraint(
        'unique(flock_id, date)',
        'There is already a daily log for this flock on this date.')

    flock_id = fields.Many2one(
        'poultry.flock', string='Flock', required=True, ondelete='cascade')
    company_id = fields.Many2one(
        'res.company', string='Company', related='flock_id.company_id',
        store=True, readonly=True)
    house_id = fields.Many2one(
        'poultry.house', string='House', related='flock_id.house_id',
        store=True, readonly=True)
    date = fields.Date('Date', required=True,
                       default=fields.Date.context_today)
    age_days = fields.Integer('Age (days)', compute='_compute_age_days')
    mortality = fields.Integer('Mortality', default=0)
    culls = fields.Integer('Culls', default=0)
    water_litres = fields.Float('Water (litres)')
    water_cost = fields.Float('Water Cost')
    temp_min = fields.Float('Min Temperature (°C)')
    temp_max = fields.Float('Max Temperature (°C)')
    eggs_collected = fields.Integer('Eggs Collected', default=0)
    eggs_broken = fields.Integer('Broken Eggs', default=0)
    closing_birds = fields.Integer(
        'Closing Birds', compute='_compute_closing_birds')
    feed_line_ids = fields.One2many(
        'poultry.daily.log.feed', 'log_id', string='Feed Issued')
    treatment_line_ids = fields.One2many(
        'poultry.daily.log.treatment', 'log_id', string='Treatments')
    egg_move_id = fields.Many2one(
        'stock.move', string='Egg Production Move', readonly=True,
        copy=False)
    egg_moved_qty = fields.Float(
        'Eggs Moved to Stock', readonly=True, copy=False, default=0.0)
    note = fields.Text('Notes')

    @api.depends('date', 'flock_id.placement_date')
    def _compute_age_days(self):
        for log in self:
            if log.date and log.flock_id.placement_date:
                log.age_days = max(
                    0, (log.date - log.flock_id.placement_date).days)
            else:
                log.age_days = 0

    @api.depends('flock_id.initial_count', 'flock_id.log_ids.mortality',
                 'flock_id.log_ids.culls', 'flock_id.sale_ids.count',
                 'flock_id.sale_ids.date', 'date')
    def _compute_closing_birds(self):
        for log in self:
            flock = log.flock_id
            dead = sum(flock.log_ids.filtered(
                lambda l: l.date <= log.date).mapped('mortality'))
            culled = sum(flock.log_ids.filtered(
                lambda l: l.date <= log.date).mapped('culls'))
            sold = sum(flock.sale_ids.filtered(
                lambda s: s.date <= log.date).mapped('count'))
            log.closing_birds = flock.initial_count - dead - culled - sold

    # ------------------------------------------------------------ egg stock
    def _sync_egg_move(self):
        """Keep egg stock in step with eggs_collected: eggs are produced
        from the virtual production location into real stock, counted in
        single eggs (the egg product's base UoM).  egg_moved_qty tracks
        how many eggs this log has already pushed to stock, so edits move
        only the delta."""
        helper = self.env['poultry.stock.helper']
        egg_template = self.env.ref(
            'poultry_farm.product_egg', raise_if_not_found=False)
        egg_product = egg_template.product_variant_id if egg_template \
            else egg_template
        for log in self:
            delta = (log.eggs_collected or 0) - log.egg_moved_qty
            if not delta or not egg_product:
                continue
            warehouse = helper._farm_warehouse(log.company_id)
            if not warehouse:
                continue
            if delta > 0:
                src = helper._farm_production_location()
                dest = warehouse.lot_stock_id
                qty = delta
            else:
                src = warehouse.lot_stock_id
                dest = helper._farm_production_location()
                qty = -delta
            move = helper._farm_do_move(
                egg_product, qty, egg_product.uom_id, src, dest,
                _('Eggs: %s', log.flock_id.name), log.company_id)
            if not log.egg_move_id:
                log.egg_move_id = move
            log.egg_moved_qty = log.eggs_collected or 0
        return True

    @api.model_create_multi
    def create(self, vals_list):
        logs = super().create(vals_list)
        for log in logs:
            if log.eggs_collected:
                log._sync_egg_move()
        return logs

    def write(self, vals):
        res = super().write(vals)
        if 'eggs_collected' in vals:
            for log in self:
                log._sync_egg_move()
        return res

    def unlink(self):
        helper = self.env['poultry.stock.helper']
        for log in self:
            if log.egg_moved_qty:
                warehouse = helper._farm_warehouse(log.company_id)
                egg_template = self.env.ref(
                    'poultry_farm.product_egg', raise_if_not_found=False)
                egg_product = egg_template.product_variant_id \
                    if egg_template else egg_template
                if warehouse and egg_product:
                    helper._farm_do_move(
                        egg_product, log.egg_moved_qty,
                        egg_product.uom_id, warehouse.lot_stock_id,
                        helper._farm_production_location(),
                        _('Eggs reversed: %s', log.flock_id.name),
                        log.company_id)
        return super().unlink()


class PoultryDailyLogFeed(models.Model):
    _name = 'poultry.daily.log.feed'
    _description = 'Daily Log Feed Line'
    _order = 'id'

    log_id = fields.Many2one(
        'poultry.daily.log', string='Daily Log', required=True,
        ondelete='cascade')
    product_id = fields.Many2one(
        'product.product', string='Feed Product', required=True,
        domain="[('type', 'in', ('consu', 'product'))]")
    phase = fields.Selection(
        [('starter', 'Starter'), ('grower', 'Grower'),
         ('finisher', 'Finisher'), ('layer', 'Layer'),
         ('pullet', 'Pullet Grower'), ('other', 'Other')],
        string='Feed Phase', default='starter', required=True)
    qty = fields.Float('Quantity', required=True, default=0.0)
    uom_id = fields.Many2one(
        'uom.uom', string='Unit', required=True,
        default=lambda self: self.env.ref('uom.product_uom_kgm'))
    qty_kg = fields.Float(
        'Quantity (kg)', compute='_compute_qty_kg', store=True)
    cost = fields.Float('Cost', readonly=True)
    move_id = fields.Many2one('stock.move', string='Stock Move',
                              readonly=True, copy=False)

    @api.depends('qty', 'uom_id')
    def _compute_qty_kg(self):
        kg = self.env.ref('uom.product_uom_kgm')
        for line in self:
            if line.uom_id:
                line.qty_kg = line.uom_id._compute_quantity(
                    line.qty, kg, round=False, raise_if_failure=False)
            else:
                line.qty_kg = line.qty

    def _issue_move(self):
        helper = self.env['poultry.stock.helper']
        log = self.log_id
        warehouse = helper._farm_warehouse(log.company_id)
        if not warehouse:
            raise UserError(_('No warehouse found for this company.'))
        move = helper._farm_do_move(
            self.product_id, self.qty, self.uom_id,
            warehouse.lot_stock_id, helper._farm_consumption_location(),
            _('Feed: %s', log.flock_id.name), log.company_id)
        self.move_id = move
        self.cost = self.qty_kg * (self.product_id.standard_price or 0.0)

    def _reverse_move(self):
        helper = self.env['poultry.stock.helper']
        if self.move_id:
            helper._farm_reverse_move(
                self.move_id, _('Feed reversed: %s',
                                self.log_id.flock_id.name))
            self.move_id = False
            self.cost = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            if line.qty:
                line._issue_move()
        return lines

    def write(self, vals):
        tracked = {'product_id', 'qty', 'uom_id'}
        if tracked & set(vals):
            for line in self:
                line._reverse_move()
            res = super().write(vals)
            for line in self:
                if line.qty:
                    line._issue_move()
            return res
        return super().write(vals)

    def unlink(self):
        for line in self:
            line._reverse_move()
        return super().unlink()


class PoultryDailyLogTreatment(models.Model):
    _name = 'poultry.daily.log.treatment'
    _description = 'Daily Log Treatment Line'
    _order = 'id'

    log_id = fields.Many2one(
        'poultry.daily.log', string='Daily Log', required=True,
        ondelete='cascade')
    name = fields.Char('Medicine / Vaccine', required=True)
    product_id = fields.Many2one(
        'product.product', string='Stock Product',
        domain="[('type', 'in', ('consu', 'product'))]",
        help='Optional: when set, the quantity is issued from stock.')
    qty = fields.Float('Quantity', default=0.0)
    uom_id = fields.Many2one('uom.uom', string='Unit')
    cost = fields.Float('Cost', readonly=True)
    move_id = fields.Many2one('stock.move', string='Stock Move',
                              readonly=True, copy=False)
    note = fields.Char('Notes')

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.uom_id = self.product_id.uom_id
            if not self.name:
                self.name = self.product_id.display_name

    def _issue_move(self):
        if not self.product_id or not self.qty:
            self.cost = 0.0
            return
        helper = self.env['poultry.stock.helper']
        log = self.log_id
        warehouse = helper._farm_warehouse(log.company_id)
        if not warehouse:
            raise UserError(_('No warehouse found for this company.'))
        uom = self.uom_id or self.product_id.uom_id
        move = helper._farm_do_move(
            self.product_id, self.qty, uom,
            warehouse.lot_stock_id, helper._farm_consumption_location(),
            _('Treatment: %s', log.flock_id.name), log.company_id)
        self.move_id = move
        qty_in_product_uom = uom._compute_quantity(
            self.qty, self.product_id.uom_id)
        self.cost = qty_in_product_uom * (self.product_id.standard_price
                                          or 0.0)

    def _reverse_move(self):
        helper = self.env['poultry.stock.helper']
        if self.move_id:
            helper._farm_reverse_move(
                self.move_id, _('Treatment reversed: %s',
                                self.log_id.flock_id.name))
            self.move_id = False
            self.cost = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            line._issue_move()
        return lines

    def write(self, vals):
        tracked = {'product_id', 'qty', 'uom_id'}
        if tracked & set(vals):
            for line in self:
                line._reverse_move()
            res = super().write(vals)
            for line in self:
                line._issue_move()
            return res
        return super().write(vals)

    def unlink(self):
        for line in self:
            line._reverse_move()
        return super().unlink()
