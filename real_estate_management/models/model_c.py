from odoo import models, fields


class ModelC(models.Model):
    _name = 'real_estate_management.model_c'  # Corrected model name
    _description = 'Model C'

    name = fields.Char(string='Name')
