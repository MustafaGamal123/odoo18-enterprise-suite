# -*- coding: utf-8 -*-
"""
Doctor Model
============
Doctor registration with specialization, schedule, and availability.
Features:
  - Unique doctor reference
  - Working days / hours
  - Consultation fee
  - Smart buttons: Appointments, Prescriptions
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


WORKING_DAYS = [
    ('mon', 'Monday'),
    ('tue', 'Tuesday'),
    ('wed', 'Wednesday'),
    ('thu', 'Thursday'),
    ('fri', 'Friday'),
    ('sat', 'Saturday'),
    ('sun', 'Sunday'),
]


class Doctor(models.Model):
    _name = 'hospital.doctor'
    _description = 'Doctor'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'name asc'

    # ── Identification ─────────────────────────────────────────────────
    name = fields.Char(string='Full Name', required=True, tracking=True, index=True)
    ref = fields.Char(
        string='Doctor ID',
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
        tracking=True,
        index=True,
    )
    image = fields.Binary(string='Photo', attachment=True)
    active = fields.Boolean(default=True, tracking=True)

    # ── Professional ───────────────────────────────────────────────────
    specialization = fields.Char(string='Specialization', required=True, tracking=True)
    degree = fields.Char(string='Degree / Qualification')
    license_number = fields.Char(string='Medical License Number', copy=False)
    experience_years = fields.Integer(string='Years of Experience')
    consultation_fee = fields.Float(string='Consultation Fee', digits=(12, 2))
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )

    # ── Relationships ──────────────────────────────────────────────────
    hospital_id = fields.Many2one(
        'hospital.hospital',
        string='Hospital',
        required=True,
        tracking=True,
        ondelete='cascade',
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        required=True,
        tracking=True,
        domain="[('hospital_id', '=', hospital_id)]",
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Related Contact',
    )
    user_id = fields.Many2one(
        'res.users',
        string='Related User',
        tracking=True,
    )

    # ── Contact ────────────────────────────────────────────────────────
    phone = fields.Char(string='Phone', tracking=True)
    mobile = fields.Char(string='Mobile')
    email = fields.Char(string='Email', tracking=True)

    # ── Schedule ───────────────────────────────────────────────────────
    working_days = fields.Many2many(
        'hospital.working.day',
        'doctor_working_day_rel',
        'doctor_id',
        'day_id',
        string='Working Days',
    )
    start_time = fields.Float(string='Start Time', default=9.0)
    end_time = fields.Float(string='End Time', default=17.0)
    slot_duration = fields.Integer(
        string='Appointment Slot (minutes)',
        default=30,
        help='Duration of each appointment slot in minutes',
    )
    is_available = fields.Boolean(
        string='Currently Available',
        default=True,
        tracking=True,
    )

    # ── Computed Counts ────────────────────────────────────────────────
    appointment_count = fields.Integer(
        string='Appointments',
        compute='_compute_counts',
    )
    prescription_count = fields.Integer(
        string='Prescriptions',
        compute='_compute_counts',
    )
    patient_count = fields.Integer(
        string='Patients',
        compute='_compute_counts',
    )

    notes = fields.Text(string='Notes')

    # ── Compute ────────────────────────────────────────────────────────
    def _compute_counts(self):
        Appointment = self.env['hospital.appointment']
        Prescription = self.env['hospital.prescription']
        for rec in self:
            appointments = Appointment.search([('doctor_id', '=', rec.id)])
            rec.appointment_count = len(appointments)
            rec.prescription_count = Prescription.search_count(
                [('doctor_id', '=', rec.id)]
            )
            rec.patient_count = len(appointments.mapped('patient_id'))

    # ── ORM ────────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('ref', _('New')) == _('New'):
                vals['ref'] = self.env['ir.sequence'].next_by_code(
                    'hospital.doctor'
                ) or _('New')
        return super().create(vals_list)

    # ── Constraints ────────────────────────────────────────────────────
    @api.constrains('start_time', 'end_time')
    def _check_schedule(self):
        for rec in self:
            if rec.start_time >= rec.end_time:
                raise ValidationError(
                    _('End time must be after start time.')
                )
            if rec.start_time < 0 or rec.end_time > 24:
                raise ValidationError(_('Time must be between 0 and 24.'))

    @api.constrains('slot_duration')
    def _check_slot(self):
        for rec in self:
            if rec.slot_duration <= 0:
                raise ValidationError(_('Slot duration must be positive.'))

    @api.constrains('consultation_fee')
    def _check_fee(self):
        for rec in self:
            if rec.consultation_fee < 0:
                raise ValidationError(
                    _('Consultation fee cannot be negative.')
                )

    _sql_constraints = [
        (
            'license_uniq',
            'unique(license_number)',
            'Medical license number must be unique!',
        ),
    ]

    # ── Onchange ──────────────────────────────────────────────────────
    @api.onchange('hospital_id')
    def _onchange_hospital(self):
        self.department_id = False

    # ── Smart Buttons ──────────────────────────────────────────────────
    def action_view_appointments(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appointments'),
            'res_model': 'hospital.appointment',
            'view_mode': 'list,form,calendar',
            'domain': [('doctor_id', '=', self.id)],
            'context': {'default_doctor_id': self.id},
        }

    def action_view_prescriptions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prescriptions'),
            'res_model': 'hospital.prescription',
            'view_mode': 'list,form',
            'domain': [('doctor_id', '=', self.id)],
            'context': {'default_doctor_id': self.id},
        }

    def action_toggle_availability(self):
        for rec in self:
            rec.is_available = not rec.is_available


class WorkingDay(models.Model):
    """
    Reference list of days of the week for doctor scheduling.
    """
    _name = 'hospital.working.day'
    _description = 'Working Day'
    _rec_name = 'name'
    _order = 'sequence'

    name = fields.Char(string='Day', required=True)
    code = fields.Char(string='Code', required=True)
    sequence = fields.Integer(string='Sequence', default=10)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Day code must be unique!'),
    ]
