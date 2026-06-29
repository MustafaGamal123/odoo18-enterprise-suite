from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    property_id = fields.Many2one(
        'real_estate_management.property',
        string='Property',
        ondelete='set null',
        index=True,
        copy=False,
    )
