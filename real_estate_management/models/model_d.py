from odoo import models, fields


class ModelD(models.Model):
    _name = 'real_estate_management.model_d'  # Corrected model name
    _description = 'Model D'
    # _log_access = False # Removed, as default is True and generally desired
    name = fields.Char(string='Name')
