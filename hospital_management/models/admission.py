# -*- coding: utf-8 -*-
"""
Admission Model
===============
Manages inpatient admissions including room assignment,
admission/discharge workflow, and stay duration calculation.
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class Admission(models.Model):
    _name = 'hospital.admission'
    _description = 'Hospital Admission'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'admission_date desc'

    # ── Reference ──────────────────────────────────────────────────────
    name = fields.Char(
        string='Admission Reference',
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
        tracking=True,
        index=True,
    )

    # ── Core ───────────────────────────────────────────────────────────
    patient_id = fields.Many2one(
        'hospital.patient',
        string='Patient',
        required=True,
        tracking=True,
        index=True,
    )
    doctor_id = fields.Many2one(
        'hospital.doctor',
        string='Attending Doctor',
        required=True,
        tracking=True,
    )
    hospital_id = fields.Many2one(
        'hospital.hospital',
        string='Hospital',
        required=True,
        tracking=True,
    )
    department_id = fields.Many2one(
        'hospital.department',
        string='Department',
        tracking=True,
    )
    room_id = fields.Many2one(
        'hospital.room',
        string='Room',
        required=True,
        tracking=True,
        domain="[('hospital_id', '=', hospital_id), ('state', '=', 'available')]",
    )
    bed_number = fields.Char(string='Bed Number')
    appointment_id = fields.Many2one(
        'hospital.appointment',
        string='Appointment Reference',
        domain="[('patient_id', '=', patient_id)]",
    )

    # ── Dates ──────────────────────────────────────────────────────────
    admission_date = fields.Datetime(
        string='Admission Date',
        required=True,
        default=fields.Datetime.now,
        tracking=True,
    )
    expected_discharge_date = fields.Date(string='Expected Discharge Date', tracking=True)
    discharge_date = fields.Datetime(string='Actual Discharge Date', tracking=True, copy=False)

    # ── Duration & Cost ────────────────────────────────────────────────
    stay_days = fields.Integer(
        string='Stay (days)',
        compute='_compute_stay_days',
        store=True,
    )
    room_cost_per_day = fields.Float(
        related='room_id.cost_per_day',
        string='Room Cost/Day',
        store=False,
    )
    total_room_cost = fields.Float(
        string='Total Room Cost',
        compute='_compute_total_room_cost',
        store=True,
        digits=(12, 2),
    )
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )

    # ── Status ─────────────────────────────────────────────────────────
    state = fields.Selection(
        [
            ('pending', 'Pending'),
            ('admitted', 'Admitted'),
            ('discharged', 'Discharged'),
            ('transferred', 'Transferred'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='pending',
        tracking=True,
        copy=False,
        required=True,
    )

    # ── Medical ────────────────────────────────────────────────────────
    admission_reason = fields.Text(string='Reason for Admission', required=True)
    diagnosis_on_discharge = fields.Text(string='Discharge Diagnosis')
    discharge_notes = fields.Text(string='Discharge Notes')
    special_care = fields.Text(string='Special Care Instructions')
    attending_nurse = fields.Char(string='Attending Nurse')

    # ── Related ────────────────────────────────────────────────────────
    room_type = fields.Selection(
        related='room_id.room_type',
        string='Room Type',
        store=False,
    )
    patient_age = fields.Integer(related='patient_id.age', string='Patient Age')
    patient_blood_group = fields.Selection(
        related='patient_id.blood_group', string='Blood Group'
    )

    notes = fields.Text(string='Notes')

    # ── Compute ────────────────────────────────────────────────────────
    @api.depends('admission_date', 'discharge_date')
    def _compute_stay_days(self):
        for rec in self:
            if rec.admission_date and rec.discharge_date:
                delta = rec.discharge_date - rec.admission_date
                rec.stay_days = max(delta.days, 1)
            elif rec.admission_date:
                from datetime import datetime
                delta = datetime.now() - rec.admission_date.replace(tzinfo=None) if isinstance(rec.admission_date, fields.Datetime) else fields.Datetime.now() - rec.admission_date
                try:
                    rec.stay_days = max(int((fields.Datetime.now() - rec.admission_date).days), 1)
                except Exception:
                    rec.stay_days = 1
            else:
                rec.stay_days = 0

    @api.depends('stay_days', 'room_id.cost_per_day')
    def _compute_total_room_cost(self):
        for rec in self:
            rec.total_room_cost = rec.stay_days * (rec.room_id.cost_per_day or 0.0)

    # ── ORM ────────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'hospital.admission'
                ) or _('New')
        return super().create(vals_list)

    # ── Constraints ────────────────────────────────────────────────────
    @api.constrains('admission_date', 'discharge_date')
    def _check_dates(self):
        for rec in self:
            if rec.discharge_date and rec.admission_date:
                if rec.discharge_date < rec.admission_date:
                    raise ValidationError(
                        _('Discharge date cannot be before admission date.')
                    )

    @api.constrains('room_id', 'state')
    def _check_room_availability(self):
        for rec in self:
            if rec.state == 'admitted' and rec.room_id:
                # Check for other active admissions in the same room
                existing = self.search([
                    ('room_id', '=', rec.room_id.id),
                    ('state', '=', 'admitted'),
                    ('id', '!=', rec.id),
                ])
                room_capacity = rec.room_id.capacity or 1
                if len(existing) >= room_capacity:
                    raise ValidationError(
                        _('Room %s is at full capacity (%s beds).')
                        % (rec.room_id.name, room_capacity)
                    )

    # ── Workflow ───────────────────────────────────────────────────────
    def action_admit(self):
        for rec in self:
            if rec.state != 'pending':
                raise UserError(_('Only pending admissions can be activated.'))
            rec.room_id.write({'state': 'occupied'})
            rec.write({'state': 'admitted'})

    def action_discharge(self):
        for rec in self:
            if rec.state != 'admitted':
                raise UserError(_('Only admitted patients can be discharged.'))
            rec.room_id.write({'state': 'available'})
            rec.write({
                'state': 'discharged',
                'discharge_date': fields.Datetime.now(),
            })

    def action_transfer(self):
        for rec in self:
            rec.write({'state': 'transferred'})

    def action_cancel(self):
        for rec in self:
            if rec.state == 'admitted':
                rec.room_id.write({'state': 'available'})
            rec.write({'state': 'cancelled'})

    # ── Onchange ──────────────────────────────────────────────────────
    @api.onchange('hospital_id')
    def _onchange_hospital(self):
        self.room_id = False
        self.department_id = False

    @api.onchange('appointment_id')
    def _onchange_appointment(self):
        if self.appointment_id:
            self.patient_id = self.appointment_id.patient_id
            self.doctor_id = self.appointment_id.doctor_id
            self.hospital_id = self.appointment_id.hospital_id
            self.department_id = self.appointment_id.department_id
