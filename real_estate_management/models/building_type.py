from odoo import models, fields, api


class BuildingType(models.Model):
    _name = 'real_estate_management.building.type'
    _description = 'Building Type'
    _order = 'name'
    _sql_constraints = [
        ('building_unique_name', 'unique("name")', 'This name already exists!')
    ]
    name = fields.Char(string='Type', required=True)
    active = fields.Boolean(string='Active', default=True)
    building_ids = fields.One2many(
        'real_estate_management.building', 'building_type_id', string='Buildings'
    )
    building_count = fields.Integer(
        compute='_compute_building_count', string='Building Count'
    )
    offer_count = fields.Integer(
        compute='_compute_offer_count', string='Offers'
    )

    @api.depends('building_ids')
    def _compute_building_count(self):
        for btype in self:
            btype.building_count = len(btype.building_ids)

    @api.depends('building_ids.offer_ids')
    def _compute_offer_count(self):
        for btype in self:
            btype.offer_count = sum(
                len(b.offer_ids) for b in btype.building_ids
            )
