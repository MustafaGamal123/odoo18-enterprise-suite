# -*- coding: utf-8 -*-
"""
Medicine Model
==============
Catalogue of medicines/drugs used in prescriptions.
Tracks name, category, unit, dosage form, and stock integration.
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MedicineCategory(models.Model):
    _name = 'hospital.medicine.category'
    _description = 'Medicine Category'
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(string='Category', required=True)
    description = fields.Text(string='Description')
    medicine_count = fields.Integer(
        string='Medicines',
        compute='_compute_medicine_count',
    )

    def _compute_medicine_count(self):
        for rec in self:
            rec.medicine_count = self.env['hospital.medicine'].search_count(
                [('category_id', '=', rec.id)]
            )

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Medicine category must be unique!'),
    ]


class Medicine(models.Model):
    _name = 'hospital.medicine'
    _description = 'Medicine'
    _inherit = ['mail.thread']
    _rec_name = 'name'
    _order = 'name'

    # ── Identification ─────────────────────────────────────────────────
    name = fields.Char(string='Medicine Name', required=True, tracking=True, index=True)
    generic_name = fields.Char(string='Generic Name')
    code = fields.Char(string='Code', copy=False, tracking=True)
    barcode = fields.Char(string='Barcode')

    # ── Classification ─────────────────────────────────────────────────
    category_id = fields.Many2one(
        'hospital.medicine.category',
        string='Category',
        tracking=True,
    )
    dosage_form = fields.Selection(
        [
            ('tablet', 'Tablet'),
            ('capsule', 'Capsule'),
            ('syrup', 'Syrup'),
            ('injection', 'Injection'),
            ('ointment', 'Ointment'),
            ('drops', 'Drops'),
            ('inhaler', 'Inhaler'),
            ('patch', 'Patch'),
            ('suppository', 'Suppository'),
            ('other', 'Other'),
        ],
        string='Dosage Form',
        default='tablet',
        required=True,
        tracking=True,
    )
    strength = fields.Char(string='Strength / Concentration', help='E.g. 500mg, 250mg/5ml')
    unit_of_measure = fields.Char(string='Unit', default='pcs')

    # ── Additional ─────────────────────────────────────────────────────
    manufacturer = fields.Char(string='Manufacturer')
    active_ingredient = fields.Text(string='Active Ingredient(s)')
    side_effects = fields.Text(string='Side Effects')
    contraindications = fields.Text(string='Contraindications')
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True, tracking=True)
    image = fields.Binary(string='Image', attachment=True)

    # ── Price ──────────────────────────────────────────────────────────
    price = fields.Float(string='Price', digits=(12, 2))
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
    )

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Medicine code must be unique!'),
    ]

    @api.constrains('price')
    def _check_price(self):
        for rec in self:
            if rec.price < 0:
                raise ValidationError(_('Price cannot be negative.'))
