# -*- coding: utf-8 -*-
"""
Prescription Model
==================
Medical prescriptions written by doctors for patients.
Each prescription can contain multiple medicine lines.
Features:
  - Unique sequence reference
  - Medicine lines with dosage instructions
  - Validity period
  - PDF report
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Prescription(models.Model):
    _name = 'hospital.prescription'
    _description = 'Prescription'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'date desc'

    # ── Reference ──────────────────────────────────────────────────────
    name = fields.Char(
        string='Prescription Reference',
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
        string='Prescribing Doctor',
        required=True,
        tracking=True,
        index=True,
    )
    appointment_id = fields.Many2one(
        'hospital.appointment',
        string='Appointment',
        tracking=True,
        domain="[('patient_id', '=', patient_id), ('doctor_id', '=', doctor_id)]",
    )
    hospital_id = fields.Many2one(
        'hospital.hospital',
        string='Hospital',
        related='doctor_id.hospital_id',
        store=True,
    )
    date = fields.Date(
        string='Prescription Date',
        default=fields.Date.today,
        required=True,
        tracking=True,
    )
    valid_until = fields.Date(string='Valid Until', tracking=True)

    # ── Status ─────────────────────────────────────────────────────────
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('dispensed', 'Dispensed'),
            ('expired', 'Expired'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        tracking=True,
        copy=False,
    )

    # ── Medical ────────────────────────────────────────────────────────
    diagnosis = fields.Text(string='Diagnosis')
    notes = fields.Text(string='Doctor Notes / Instructions')
    medicine_line_ids = fields.One2many(
        'hospital.prescription.line',
        'prescription_id',
        string='Medicines',
        copy=True,
    )

    # ── Related ────────────────────────────────────────────────────────
    patient_age = fields.Integer(related='patient_id.age', string='Patient Age')
    patient_gender = fields.Selection(
        related='patient_id.gender', string='Gender'
    )
    patient_blood_group = fields.Selection(
        related='patient_id.blood_group', string='Blood Group'
    )
    patient_allergies = fields.Text(
        related='patient_id.known_allergies', string='Known Allergies'
    )

    # ── ORM ────────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'hospital.prescription'
                ) or _('New')
        return super().create(vals_list)

    # ── Workflow ───────────────────────────────────────────────────────
    def action_confirm(self):
        for rec in self:
            if not rec.medicine_line_ids:
                raise ValidationError(
                    _('Cannot confirm prescription without medicines.')
                )
            rec.write({'state': 'confirmed'})

    def action_dispense(self):
        for rec in self:
            rec.write({'state': 'dispensed'})

    def action_cancel(self):
        for rec in self:
            rec.write({'state': 'cancelled'})

    def action_draft(self):
        for rec in self:
            rec.write({'state': 'draft'})

    # ── Print ──────────────────────────────────────────────────────────
    def action_print_prescription(self):
        return self.env.ref(
            'hospital_management.action_report_prescription'
        ).report_action(self)

    # ── Onchange ──────────────────────────────────────────────────────
    @api.onchange('appointment_id')
    def _onchange_appointment(self):
        if self.appointment_id:
            self.patient_id = self.appointment_id.patient_id
            self.doctor_id = self.appointment_id.doctor_id
            self.diagnosis = self.appointment_id.diagnosis


class PrescriptionLine(models.Model):
    """
    Individual medicine line within a prescription.
    """
    _name = 'hospital.prescription.line'
    _description = 'Prescription Line'
    _order = 'sequence, id'

    sequence = fields.Integer(string='Sequence', default=10)
    prescription_id = fields.Many2one(
        'hospital.prescription',
        string='Prescription',
        required=True,
        ondelete='cascade',
    )
    medicine_id = fields.Many2one(
        'hospital.medicine',
        string='Medicine',
        required=True,
    )

    # ── Related from medicine ─────────────────────────────────────────
    dosage_form = fields.Selection(
        related='medicine_id.dosage_form',
        string='Form',
        store=False,
    )
    strength = fields.Char(related='medicine_id.strength', string='Strength', store=False)

    # ── Dosage Instructions ────────────────────────────────────────────
    dosage = fields.Char(string='Dosage', required=True, help='E.g. 1 tablet, 5ml')
    frequency = fields.Selection(
        [
            ('once', 'Once Daily'),
            ('twice', 'Twice Daily'),
            ('thrice', 'Three Times Daily'),
            ('four', 'Four Times Daily'),
            ('every4h', 'Every 4 Hours'),
            ('every6h', 'Every 6 Hours'),
            ('every8h', 'Every 8 Hours'),
            ('every12h', 'Every 12 Hours'),
            ('as_needed', 'As Needed'),
            ('other', 'Other'),
        ],
        string='Frequency',
        required=True,
        default='once',
    )
    duration = fields.Integer(string='Duration (days)', default=7)
    route = fields.Selection(
        [
            ('oral', 'Oral'),
            ('topical', 'Topical'),
            ('intravenous', 'Intravenous'),
            ('intramuscular', 'Intramuscular'),
            ('subcutaneous', 'Subcutaneous'),
            ('inhalation', 'Inhalation'),
            ('rectal', 'Rectal'),
            ('other', 'Other'),
        ],
        string='Route',
        default='oral',
    )
    instructions = fields.Char(
        string='Special Instructions',
        help='E.g. Take with food, Avoid alcohol',
    )
    quantity = fields.Float(string='Quantity', digits=(10, 2), default=1.0)
    unit_price = fields.Float(
        related='medicine_id.price',
        string='Unit Price',
        store=False,
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.constrains('duration')
    def _check_duration(self):
        for line in self:
            if line.duration <= 0:
                raise ValidationError(_('Duration must be positive.'))

    @api.constrains('quantity')
    def _check_quantity(self):
        for line in self:
            if line.quantity <= 0:
                raise ValidationError(_('Quantity must be positive.'))
