# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class AppointmentWizard(models.TransientModel):
    _name = 'hospital.appointment.wizard'
    _description = 'Appointment Wizard'

    patient_id = fields.Many2one('hospital.patient', string='Patient', required=True)
    doctor_id = fields.Many2one('hospital.doctor', string='Doctor', required=True)
    hospital_id = fields.Many2one('hospital.hospital', string='Hospital', required=True)
    appointment_date = fields.Datetime(string='Date', required=True, default=fields.Datetime.now)

    @api.onchange('patient_id')
    def _onchange_patient(self):
        if self.patient_id:
            self.hospital_id = self.patient_id.hospital_id

    @api.onchange('doctor_id')
    def _onchange_doctor(self):
        if self.doctor_id:
            self.hospital_id = self.doctor_id.hospital_id

    def action_create_appointment(self):
        self.ensure_one()
        if not self.doctor_id.is_available:
            raise ValidationError(_('Selected doctor is not available.'))
        
        appointment = self.env['hospital.appointment'].create({
            'patient_id': self.patient_id.id,
            'doctor_id': self.doctor_id.id,
            'hospital_id': self.hospital_id.id,
            'appointment_date': self.appointment_date,
        })
        
        return {
            'name': _('Appointment'),
            'type': 'ir.actions.act_window',
            'res_model': 'hospital.appointment',
            'res_id': appointment.id,
            'view_mode': 'form',
            'target': 'current',
        }
