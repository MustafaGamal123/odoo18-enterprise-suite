from odoo import models


class ModelA(models.AbstractModel):
    _name = 'real_estate_management.model_a'  # Corrected model name
    _description = 'Model A'
    _log_access = False
