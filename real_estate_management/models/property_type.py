from odoo import models, fields, api


class PropertyType(models.Model):
    _name = 'real_estate_management.property.type'
    _description = 'Property Type'
    _order = 'name'
    _sql_constraints = [
        ('property_unique_name', 'unique("name")',
         'The property type name must be unique!')
    ]
    name = fields.Char(string='Type', required=True)
    active = fields.Boolean(string='Active', default=True)
    property_ids = fields.One2many(
        'real_estate_management.property', 'property_type_id', string='Properties'
    )
    property_count = fields.Integer(
        compute='_compute_property_count', string='Property Count'
    )
    offer_count = fields.Integer(
        compute='_compute_offer_count', string='Offers'
    )

    @api.depends('property_ids')
    def _compute_property_count(self):
        for ptype in self:
            ptype.property_count = len(ptype.property_ids)

    @api.depends('property_ids.offer_ids')
    def _compute_offer_count(self):
        for ptype in self:
            ptype.offer_count = sum(
                len(p.offer_ids) for p in ptype.property_ids
            )
