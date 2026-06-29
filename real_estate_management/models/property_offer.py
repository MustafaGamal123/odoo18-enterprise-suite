from odoo import models, fields, api
from datetime import timedelta


class PropertyOffer(models.Model):
    _name = 'real_estate_management.property.offer'
    _description = 'Property Offer'
    _order = 'price desc'

    price = fields.Float(string='Price', required=True, digits=(
        16, 4), min_display_digits=4, default=0.0)
    partner_id = fields.Many2one(
        'res.partner', string='Partner', required=True)
    property_id = fields.Many2one(
        'real_estate_management.property', string='Property', required=True
    )
    validity = fields.Integer(string='Validity (days)', default=7)
    date_deadline = fields.Date(
        string='Deadline',
        compute='_compute_date_deadline',
        inverse='_inverse_date_deadline',
        store=True,
    )
    status = fields.Selection(
        [('pending', 'Pending'),
         ('accepted', 'Accepted'),
         ('refused', 'Refused')],
        default='pending',
        string='Status',
        copy=False,
    )

    # ── Computed ─────────────────────────────────────────────────────────
    @api.depends('validity', 'create_date')
    def _compute_date_deadline(self):
        for offer in self:
            base = (offer.create_date.date()
                    if offer.create_date else fields.Date.today())
            offer.date_deadline = base + timedelta(days=offer.validity)

    def _inverse_date_deadline(self):
        for offer in self:
            base = (offer.create_date.date()
                    if offer.create_date else fields.Date.today())
            offer.validity = (offer.date_deadline - base).days

    # ── Actions ──────────────────────────────────────────────────────────
    def action_accept(self):
        for offer in self:
            # Refuse all other offers on the same property
            (offer.property_id.offer_ids - offer).write({'status': 'refused'})
            offer.status = 'accepted'
            offer.property_id.write({
                'selling_price': offer.price,
                'partner_id':    offer.partner_id.id,
                'state':         'pending',
            })

    def action_refuse(self):
        self.write({'status': 'refused'})
