from odoo import models


class Client(models.Model):
    _name = 'real_estate_management.client'  # Corrected model name
    _description = 'Client'
    _inherit = 'real_estate_management.owner'
