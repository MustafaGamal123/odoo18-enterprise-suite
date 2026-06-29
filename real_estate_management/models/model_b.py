from odoo import models, fields


class ModelB(models.Model):
    _name = 'real_estate_management.model_b'  # Corrected model name
    _description = 'Model B'
    # _log_access = False # Removed, as default is True and generally desired
    name = fields.Char(string='Name')
