import logging

from odoo import models, fields

_logger = logging.getLogger(__name__)


class Owner(models.Model):
    _name = 'real_estate_management.owner'
    _description = 'Property Owner'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(required=True, default='New')  # Removed size=12
    active = fields.Boolean(string='Active', default=True)
    phone = fields.Char()
    address = fields.Char()

    property_ids = fields.One2many(
        'real_estate_management.property', 'owner_id', string='Properties'
    )
