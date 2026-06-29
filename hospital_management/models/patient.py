# -*- coding: utf-8 -*-
"""
Patient Model
=============
Core model for patient registration and management.
Features:
  - Unique sequence number (PAT/YYYY/XXXXX)
  - Age & BMI computation
  - Medical history & disease tracking
  - Emergency contacts
  - Smart buttons to appointments, prescriptions, admissions
"""
from datetime import date
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Patient(models.Model):
    _name = 'hospital.patient'
    _description = 'Patient'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'name asc'

    # ── Identification ─────────────────────────────────────────────────
    name = fields.Char(
        string='Full Name',
        required=True,
        tracking=True,
        index=True,
    )
    ref = fields.Char(
        string='Patient ID',
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
        tracking=True,
        index=True,
    )
    image = fields.Binary(string='Photo', attachment=True)
    active = fields.Boolean(default=True, tracking=True)

    # ── Demographics ───────────────────────────────────────────────────
    date_of_birth = fields.Date(string='Date of Birth', tracking=True)
    age = fields.Integer(
        string='Age',
        compute='_compute_age',
        store=True,
        tracking=True,
    )
    gender = fields.Selection(
        [
            ('male', 'Male'),
            ('female', 'Female'),
            ('other', 'Other'),
        ],
        string='Gender',
        required=True,
        default='male',
        tracking=True,
    )
    blood_group = fields.Selection(
        [
            ('A+', 'A+'),
            ('A-', 'A-'),
            ('B+', 'B+'),
            ('B-', 'B-'),
            ('AB+', 'AB+'),
            ('AB-', 'AB-'),
            ('O+', 'O+'),
            ('O-', 'O-'),
        ],
        string='Blood Group',
        tracking=True,
    )
    marital_status = fields.Selection(
        [
            ('single', 'Single'),
            ('married', 'Married'),
            ('divorced', 'Divorced'),
            ('widowed', 'Widowed'),
        ],
        string='Marital Status',
    )
    nationality_id = fields.Many2one('res.country', string='Nationality')
    national_id = fields.Char(string='National ID / Passport')

    # ── Contact ────────────────────────────────────────────────────────
    phone = fields.Char(string='Phone', tracking=True)
    mobile = fields.Char(string='Mobile')
    email = fields.Char(string='Email')
    street = fields.Char(string='Street')
    street2 = fields.Char(string='Street 2')
    city = fields.Char(string='City')
    state_id = fields.Many2one(
        'res.country.state',
        string='State',
        domain="[('country_id', '=', country_id)]",
    )
    country_id = fields.Many2one('res.country', string='Country')
    zip = fields.Char(string='ZIP')

    # ── Hospital ───────────────────────────────────────────────────────
    hospital_id = fields.Many2one(
        'hospital.hospital',
        string='Hospital',
        required=True,
        tracking=True,
    )
    registration_date = fields.Date(
        string='Registration Date',
        default=fields.Date.today,
        tracking=True,
    )

    # ── BMI ────────────────────────────────────────────────────────────
    height = fields.Float(string='Height (cm)', digits=(5, 2))
    weight = fields.Float(string='Weight (kg)', digits=(5, 2))
    bmi = fields.Float(
        string='BMI',
        compute='_compute_bmi',
        store=True,
        digits=(5, 2),
    )
    bmi_category = fields.Char(
        string='BMI Category',
        compute='_compute_bmi',
        store=True,
    )

    # ── Medical History ────────────────────────────────────────────────
    medical_history = fields.Text(string='Medical History')
    known_allergies = fields.Text(string='Known Allergies')
    current_medications = fields.Text(string='Current Medications')
    disease_ids = fields.Many2many(
        'hospital.disease',
        'patient_disease_rel',
        'patient_id',
        'disease_id',
        string='Diseases / Conditions',
    )
    notes = fields.Text(string='Internal Notes')

    # ── Emergency Contact ──────────────────────────────────────────────
    emergency_contact_name = fields.Char(string='Emergency Contact Name')
    emergency_contact_phone = fields.Char(string='Emergency Contact Phone')
    emergency_contact_relation = fields.Selection(
        [
            ('spouse', 'Spouse'),
            ('parent', 'Parent'),
            ('child', 'Child'),
            ('sibling', 'Sibling'),
            ('friend', 'Friend'),
            ('other', 'Other'),
        ],
        string='Relationship',
    )

    # ── Smart Button Counts ────────────────────────────────────────────
    appointment_count = fields.Integer(
        string='Appointments',
        compute='_compute_counts',
    )
    prescription_count = fields.Integer(
        string='Prescriptions',
        compute='_compute_counts',
    )
    admission_count = fields.Integer(
        string='Admissions',
        compute='_compute_counts',
    )

    # ── Compute Methods ────────────────────────────────────────────────
    @api.depends('date_of_birth')
    def _compute_age(self):
        today = date.today()
        for rec in self:
            if rec.date_of_birth:
                dob = rec.date_of_birth
                rec.age = (
                    today.year
                    - dob.year
                    - ((today.month, today.day) < (dob.month, dob.day))
                )
            else:
                rec.age = 0

    @api.depends('height', 'weight')
    def _compute_bmi(self):
        for rec in self:
            if rec.height and rec.weight and rec.height > 0:
                height_m = rec.height / 100.0
                bmi = rec.weight / (height_m ** 2)
                rec.bmi = round(bmi, 2)
                if bmi < 18.5:
                    rec.bmi_category = 'Underweight'
                elif bmi < 25:
                    rec.bmi_category = 'Normal Weight'
                elif bmi < 30:
                    rec.bmi_category = 'Overweight'
                else:
                    rec.bmi_category = 'Obese'
            else:
                rec.bmi = 0.0
                rec.bmi_category = ''

    def _compute_counts(self):
        Appointment = self.env['hospital.appointment']
        Prescription = self.env['hospital.prescription']
        Admission = self.env['hospital.admission']
        for rec in self:
            rec.appointment_count = Appointment.search_count(
                [('patient_id', '=', rec.id)]
            )
            rec.prescription_count = Prescription.search_count(
                [('patient_id', '=', rec.id)]
            )
            rec.admission_count = Admission.search_count(
                [('patient_id', '=', rec.id)]
            )

    # ── ORM Overrides ──────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('ref', _('New')) == _('New'):
                vals['ref'] = self.env['ir.sequence'].next_by_code(
                    'hospital.patient'
                ) or _('New')
        return super().create(vals_list)

    # ── Constraints ────────────────────────────────────────────────────
    @api.constrains('date_of_birth')
    def _check_dob(self):
        for rec in self:
            if rec.date_of_birth and rec.date_of_birth > date.today():
                raise ValidationError(
                    _('Date of birth cannot be in the future.')
                )

    @api.constrains('height', 'weight')
    def _check_vitals(self):
        for rec in self:
            if rec.height and rec.height <= 0:
                raise ValidationError(_('Height must be positive.'))
            if rec.weight and rec.weight <= 0:
                raise ValidationError(_('Weight must be positive.'))

    # ── Smart Buttons ──────────────────────────────────────────────────
    def action_view_appointments(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appointments'),
            'res_model': 'hospital.appointment',
            'view_mode': 'list,form,calendar',
            'domain': [('patient_id', '=', self.id)],
            'context': {'default_patient_id': self.id},
        }

    def action_view_prescriptions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prescriptions'),
            'res_model': 'hospital.prescription',
            'view_mode': 'list,form',
            'domain': [('patient_id', '=', self.id)],
            'context': {'default_patient_id': self.id},
        }

    def action_view_admissions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Admissions'),
            'res_model': 'hospital.admission',
            'view_mode': 'list,form',
            'domain': [('patient_id', '=', self.id)],
            'context': {'default_patient_id': self.id},
        }

    # ── Onchange ──────────────────────────────────────────────────────
    @api.onchange('date_of_birth')
    def _onchange_dob(self):
        if self.date_of_birth:
            today = date.today()
            dob = self.date_of_birth
            self.age = (
                today.year
                - dob.year
                - ((today.month, today.day) < (dob.month, dob.day))
            )


class Disease(models.Model):
    """
    Disease / Condition catalogue used in patient records.
    """
    _name = 'hospital.disease'
    _description = 'Disease / Condition'
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(string='Disease / Condition', required=True, index=True)
    icd_code = fields.Char(string='ICD Code')
    description = fields.Text(string='Description')
    is_chronic = fields.Boolean(string='Chronic', default=False)
    is_infectious = fields.Boolean(string='Infectious', default=False)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Disease name must be unique!'),
    ]
