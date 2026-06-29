# -*- coding: utf-8 -*-
"""
Appointment Model
=================
Manages patient appointments with full status workflow:
  waiting → confirmed → completed / cancelled

Features:
  - Doctor availability validation
  - Sequence number generation
  - Email notification on status change
  - Calendar view support
  - Follow-up appointment linking
"""
from datetime import timedelta
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class Appointment(models.Model):
    _name = 'hospital.appointment'
    _description = 'Appointment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'appointment_date desc'

    # ── Reference ──────────────────────────────────────────────────────
    name = fields.Char(
        string='Appointment Reference',
        copy=False,
        readonly=True,
        default=lambda self: _('New'),
        tracking=True,
        index=True,
    )

    # ── Core Fields ────────────────────────────────────────────────────
    patient_id = fields.Many2one(
        'hospital.patient',
        string='Patient',
        required=True,
        tracking=True,
        index=True,
    )
    doctor_id = fields.Many2one(
        'hospital.doctor',
        string='Doctor',
        required=True,
        tracking=True,
        index=True,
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
        related='doctor_id.department_id',
        store=True,
        readonly=True,
    )

    # ── Schedule ───────────────────────────────────────────────────────
    appointment_date = fields.Datetime(
        string='Appointment Date & Time',
        required=True,
        tracking=True,
        default=fields.Datetime.now,
    )
    end_datetime = fields.Datetime(
        string='End Time',
        compute='_compute_end_datetime',
        store=True,
    )
    duration = fields.Float(
        string='Duration (hours)',
        compute='_compute_end_datetime',
        store=True,
    )

    # ── Status ─────────────────────────────────────────────────────────
    state = fields.Selection(
        [
            ('waiting', 'Waiting'),
            ('confirmed', 'Confirmed'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
            ('no_show', 'No Show'),
        ],
        string='Status',
        default='waiting',
        tracking=True,
        copy=False,
        required=True,
    )
    priority = fields.Selection(
        [
            ('0', 'Normal'),
            ('1', 'Urgent'),
            ('2', 'Emergency'),
        ],
        string='Priority',
        default='0',
        tracking=True,
    )

    # ── Medical ────────────────────────────────────────────────────────
    appointment_type = fields.Selection(
        [
            ('new', 'New Patient'),
            ('follow_up', 'Follow-up'),
            ('emergency', 'Emergency'),
            ('routine', 'Routine Check-up'),
            ('specialist', 'Specialist Referral'),
        ],
        string='Appointment Type',
        default='new',
        tracking=True,
    )
    chief_complaint = fields.Text(string='Chief Complaint')
    symptoms = fields.Text(string='Symptoms')
    diagnosis = fields.Text(string='Diagnosis')
    notes = fields.Text(string='Doctor Notes')

    # ── Follow-up ──────────────────────────────────────────────────────
    follow_up_date = fields.Date(string='Follow-up Date')
    parent_appointment_id = fields.Many2one(
        'hospital.appointment',
        string='Previous Appointment',
        copy=False,
    )
    follow_up_ids = fields.One2many(
        'hospital.appointment',
        'parent_appointment_id',
        string='Follow-up Appointments',
    )

    # ── Related Fields ─────────────────────────────────────────────────
    patient_age = fields.Integer(
        string='Patient Age',
        related='patient_id.age',
        store=False,
    )
    patient_gender = fields.Selection(
        related='patient_id.gender',
        store=False,
        string='Gender',
    )
    patient_blood_group = fields.Selection(
        related='patient_id.blood_group',
        store=False,
        string='Blood Group',
    )
    doctor_specialization = fields.Char(
        related='doctor_id.specialization',
        store=False,
        string='Specialization',
    )

    # ── Prescription ───────────────────────────────────────────────────
    prescription_ids = fields.One2many(
        'hospital.prescription',
        'appointment_id',
        string='Prescriptions',
    )
    prescription_count = fields.Integer(
        string='Prescriptions',
        compute='_compute_prescription_count',
    )

    # ── Invoice ────────────────────────────────────────────────────────
    invoice_id = fields.Many2one(
        'account.move',
        string='Invoice',
        copy=False,
        tracking=True,
    )
    invoice_state = fields.Selection(
        related='invoice_id.payment_state',
        string='Payment Status',
        store=False,
    )
    consultation_fee = fields.Float(
        related='doctor_id.consultation_fee',
        string='Consultation Fee',
        store=False,
    )

    # ── Calendar Support ───────────────────────────────────────────────
    color = fields.Integer(string='Color', compute='_compute_color')

    # ── Compute Methods ────────────────────────────────────────────────
    @api.depends('appointment_date', 'doctor_id')
    def _compute_end_datetime(self):
        for rec in self:
            if rec.appointment_date and rec.doctor_id:
                slot = rec.doctor_id.slot_duration or 30
                rec.end_datetime = rec.appointment_date + timedelta(minutes=slot)
                rec.duration = slot / 60.0
            elif rec.appointment_date:
                rec.end_datetime = rec.appointment_date + timedelta(minutes=30)
                rec.duration = 0.5
            else:
                rec.end_datetime = False
                rec.duration = 0.0

    def _compute_prescription_count(self):
        for rec in self:
            rec.prescription_count = len(rec.prescription_ids)

    @api.depends('state', 'priority')
    def _compute_color(self):
        color_map = {
            'waiting': 3,
            'confirmed': 4,
            'completed': 10,
            'cancelled': 1,
            'no_show': 2,
        }
        for rec in self:
            if rec.priority == '2':
                rec.color = 1  # Red for emergency
            else:
                rec.color = color_map.get(rec.state, 0)

    # ── ORM ────────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'hospital.appointment'
                ) or _('New')
        return super().create(vals_list)

    # ── Constraints ────────────────────────────────────────────────────
    @api.constrains('appointment_date', 'doctor_id')
    def _check_doctor_availability(self):
        for rec in self:
            if not rec.appointment_date or not rec.doctor_id:
                continue
            if not rec.doctor_id.is_available:
                raise ValidationError(
                    _('Doctor %s is not currently available.') % rec.doctor_id.name
                )
            # Check for overlapping appointments with same doctor
            slot = rec.doctor_id.slot_duration or 30
            end = rec.appointment_date + timedelta(minutes=slot)
            overlapping = self.search([
                ('doctor_id', '=', rec.doctor_id.id),
                ('id', '!=', rec.id),
                ('state', 'not in', ['cancelled', 'no_show']),
                ('appointment_date', '<', end),
                ('end_datetime', '>', rec.appointment_date),
            ])
            if overlapping:
                raise ValidationError(
                    _(
                        'Doctor %s already has an appointment during this time slot.\n'
                        'Conflicting appointment: %s'
                    ) % (rec.doctor_id.name, overlapping[0].name)
                )

    @api.constrains('appointment_date')
    def _check_appointment_date(self):
        for rec in self:
            if rec.appointment_date and rec.appointment_date < fields.Datetime.now():
                if rec.state == 'waiting':
                    pass  # Allow creating past appointments (data entry)

    # ── Workflow Actions ───────────────────────────────────────────────
    def action_confirm(self):
        for rec in self:
            if rec.state != 'waiting':
                raise UserError(_('Only waiting appointments can be confirmed.'))
            rec.write({'state': 'confirmed'})
            rec._send_appointment_email('confirmed')

    def action_complete(self):
        for rec in self:
            if rec.state not in ('waiting', 'confirmed'):
                raise UserError(_('Only waiting or confirmed appointments can be completed.'))
            rec.write({'state': 'completed'})

    def action_cancel(self):
        for rec in self:
            if rec.state == 'completed':
                raise UserError(_('Completed appointments cannot be cancelled.'))
            rec.write({'state': 'cancelled'})
            rec._send_appointment_email('cancelled')

    def action_no_show(self):
        for rec in self:
            if rec.state not in ('waiting', 'confirmed'):
                raise UserError(_('Cannot mark as no-show from current state.'))
            rec.write({'state': 'no_show'})

    def action_reset_waiting(self):
        for rec in self:
            if rec.state not in ('cancelled', 'no_show'):
                raise UserError(_('Can only reset cancelled or no-show appointments.'))
            rec.write({'state': 'waiting'})

    # ── Email Notification ─────────────────────────────────────────────
    def _send_appointment_email(self, state):
        template_mapping = {
            'confirmed': 'hospital_management.email_template_appointment_confirmed',
            'cancelled': 'hospital_management.email_template_appointment_cancelled',
        }
        template_ref = template_mapping.get(state)
        if template_ref:
            try:
                template = self.env.ref(template_ref)
                for rec in self:
                    if rec.patient_id.email:
                        template.send_mail(rec.id, force_send=True)
            except Exception:
                pass  # Email failure should not block workflow

    # ── Smart Buttons ──────────────────────────────────────────────────
    def action_view_prescriptions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Prescriptions'),
            'res_model': 'hospital.prescription',
            'view_mode': 'list,form',
            'domain': [('appointment_id', '=', self.id)],
            'context': {
                'default_appointment_id': self.id,
                'default_patient_id': self.patient_id.id,
                'default_doctor_id': self.doctor_id.id,
            },
        }

    def action_create_invoice(self):
        """Create invoice for appointment consultation fee."""
        self.ensure_one()
        if self.invoice_id:
            return {
                'type': 'ir.actions.act_window',
                'name': _('Invoice'),
                'res_model': 'account.move',
                'res_id': self.invoice_id.id,
                'view_mode': 'form',
            }
        partner = self.patient_id.partner_id if hasattr(self.patient_id, 'partner_id') else False
        if not partner:
            # Create a partner from patient data
            partner = self.env['res.partner'].create({
                'name': self.patient_id.name,
                'phone': self.patient_id.phone,
                'email': self.patient_id.email,
                'is_company': False,
            })
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [(0, 0, {
                'name': _('Consultation Fee - %s') % self.name,
                'quantity': 1,
                'price_unit': self.consultation_fee or 0.0,
            })],
        })
        self.invoice_id = invoice.id
        return {
            'type': 'ir.actions.act_window',
            'name': _('Invoice'),
            'res_model': 'account.move',
            'res_id': invoice.id,
            'view_mode': 'form',
        }

    def action_view_invoice(self):
        """Open the linked invoice for this appointment."""
        self.ensure_one()
        if not self.invoice_id:
            return {}
        return {
            'type': 'ir.actions.act_window',
            'name': _('Invoice'),
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_create_follow_up(self):
        """Create a follow-up appointment."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Follow-up'),
            'res_model': 'hospital.appointment',
            'view_mode': 'form',
            'context': {
                'default_patient_id': self.patient_id.id,
                'default_doctor_id': self.doctor_id.id,
                'default_hospital_id': self.hospital_id.id,
                'default_parent_appointment_id': self.id,
                'default_appointment_type': 'follow_up',
            },
        }

    # ── Onchange ──────────────────────────────────────────────────────
    @api.onchange('patient_id')
    def _onchange_patient(self):
        if self.patient_id:
            self.hospital_id = self.patient_id.hospital_id

    @api.onchange('doctor_id')
    def _onchange_doctor(self):
        if self.doctor_id:
            self.hospital_id = self.doctor_id.hospital_id
