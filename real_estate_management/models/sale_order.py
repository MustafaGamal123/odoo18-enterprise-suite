from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    property_id = fields.Many2one(
        'real_estate_management.property',
        string='Property',
        ondelete='set null',
        index=True,
        copy=False,
    )

    def action_confirm(self):
        records = super().action_confirm()
        return records
