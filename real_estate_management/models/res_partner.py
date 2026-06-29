from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'
    property_id = fields.Many2one('real_estate_management.property', string="Property")
    currency_id = fields.Many2one(
        'res.currency', related='property_id.currency_id', string="Currency")
    price = fields.Monetary(related='property_id.selling_price',
                            string="Selling Price", currency_field='currency_id')
