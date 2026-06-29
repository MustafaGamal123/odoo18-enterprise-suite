from odoo import models, fields


class PropertyTag(models.Model):
    _name = 'real_estate_management.property.tag'
    _description = 'Property Tag'
    _order = 'name'
    _sql_constraints = [
        ('name_unique', 'unique(name)', 'The tag name must be unique!')
    ]

    name = fields.Char(string='Tag', required=True)
    active = fields.Boolean(string='Active', default=True)
    color = fields.Integer(string='Color Index')
