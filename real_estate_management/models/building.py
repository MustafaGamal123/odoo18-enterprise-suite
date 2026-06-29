from odoo import fields, models, api
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class Building(models.Model):
    _name = 'real_estate_management.building'
    _description = "Building Record"
    _rec_name = 'code'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The building name must be unique!'),
    ]

    name = fields.Char(string='Name', required=True)
    no = fields.Integer(string='Number')
    code = fields.Char(string='Code')
    description = fields.Text(string='Description')
    postcode = fields.Char(string='Post Code')
    date_availability = fields.Date(string="Available From", copy=False,
                                    default=lambda self: fields.Date.today() + relativedelta(months=3))
    expected_price = fields.Monetary(
        string="Expected Price", currency_field='currency_id', default=0.0)
    selling_price = fields.Monetary(
        string="Selling Price", copy=False, currency_field='currency_id', default=0.0)
    diff_price = fields.Monetary(
        string="Difference Price", compute="_compute_diff_price", store=True, currency_field='currency_id')
    bedrooms = fields.Integer(string="Bedrooms", default=2)
    living_area = fields.Integer(string="Living Area (sqm)")
    facades = fields.Integer(string="Facades")
    garage = fields.Boolean(string="Garage")
    garden = fields.Boolean(string="Garden")
    garden_area = fields.Integer(string="Garden Area (sqm)")
    garden_orientation = fields.Selection(
        [('north', 'North'), ('south', 'South'),
         ('east', 'East'), ('west', 'West')],
        string="Garden Orientation"
    )
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [('new', 'New'), ('offer_received', 'Offer Received'), ('offer_accepted', 'Offer Accepted'),
         ('sold', 'Sold'), ('cancelled', 'Cancelled')],
        string="Status", required=True, copy=False, default='new'
    )
    building_type_id = fields.Many2one(
        "real_estate_management.building.type", string="Building Type")
    tag_ids = fields.Many2many("real_estate_management.building.tag", string="Tags")
    offer_ids = fields.One2many(
        "real_estate_management.building.offer", "building_id", string="Offers")
    salesperson_id = fields.Many2one(
        'res.users', string='Salesperson', default=lambda self: self.env.user
    )
    buyer_id = fields.Many2one(
        'res.partner', string='Buyer', readonly=True, copy=False)
    currency_id = fields.Many2one(
        'res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    best_offer = fields.Monetary(
        string="Best Offer", compute="_compute_best_offer", store=True, currency_field='currency_id')

    @api.depends('expected_price', 'selling_price')
    def _compute_diff_price(self):
        for record in self:
            # If selling price is 0, no difference yet, or if selling price is higher than expected,
            # it might indicate a special case or an error.
            # For now, let's calculate the actual difference.
            record.diff_price = record.expected_price - record.selling_price

    @api.depends('offer_ids.price')
    def _compute_best_offer(self):
        for record in self:
            record.best_offer = max(
                record.offer_ids.mapped('price'), default=0.0)

    @api.onchange('garden')
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = 'north'
        else:
            self.garden_area = 0
            self.garden_orientation = False

    @api.constrains('expected_price', 'selling_price')
    def _check_prices(self):
        for record in self:
            if record.expected_price <= 0:
                raise ValidationError(
                    "The expected price must be strictly positive.")
            if record.selling_price != 0 and record.selling_price < record.expected_price * 0.9:
                raise ValidationError(
                    "The selling price cannot be lower than 90% of the expected price.")

    def action_set_new(self):
        self.write({'state': 'new'})

    def action_set_offer_received(self):
        self.write({'state': 'offer_received'})

    def action_set_offer_accepted(self):
        # This action should ideally be called from an offer, setting the buyer and selling price
        # For now, it just changes the state.
        self.write({'state': 'offer_accepted'})

    def action_set_sold(self):
        for record in self:
            if record.state == 'cancelled':
                raise UserError("Cancelled buildings cannot be sold.")
            record.state = 'sold'

    def action_set_cancelled(self):
        for record in self:
            if record.state == 'sold':
                raise UserError("Sold buildings cannot be cancelled.")
            record.state = 'cancelled'

    def action_reset_new(self):
        self.write({'state': 'new', 'selling_price': 0, 'buyer_id': False})
