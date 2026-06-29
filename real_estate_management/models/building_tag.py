from odoo import models, fields


class BuildingTag(models.Model):
    _name = 'real_estate_management.building.tag'
    _description = 'Building Tag'
    _order = 'name'

    name = fields.Char(string='Tag', required=True)
    active = fields.Boolean(string='Active', default=True)
    color = fields.Integer(string='Color Index')
