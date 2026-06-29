# -*- coding: utf-8 -*-
"""
Hospital Model
==============
Represents a hospital/clinic entity. Acts as the top-level
organizational unit that departments, doctors, and rooms belong to.
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Hospital(models.Model):
    _name = 'hospital.hospital'
    _description = 'Hospital'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'name asc'

    # ── Basic Information ──────────────────────────────────────────────
    name = fields.Char(
        string='Hospital Name',
        required=True,
        tracking=True,
        index=True,
    )
    code = fields.Char(
        string='Code',
        required=True,
        tracking=True,
        copy=False,
        index=True,
    )
    logo = fields.Binary(string='Logo', attachment=True)
    active = fields.Boolean(string='Active', default=True, tracking=True)

    # ── Contact Information ────────────────────────────────────────────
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
    phone = fields.Char(string='Phone', tracking=True)
    email = fields.Char(string='Email', tracking=True)
    website = fields.Char(string='Website')

    # ── Relational Fields ──────────────────────────────────────────────
    department_ids = fields.One2many(
        'hospital.department',
        'hospital_id',
        string='Departments',
    )
    room_ids = fields.One2many(
        'hospital.room',
        'hospital_id',
        string='Rooms',
    )

    # ── Computed Fields ────────────────────────────────────────────────
    department_count = fields.Integer(
        string='Departments',
        compute='_compute_department_count',
        store=True,
    )
    room_count = fields.Integer(
        string='Rooms',
        compute='_compute_room_count',
        store=True,
    )
    doctor_count = fields.Integer(
        string='Doctors',
        compute='_compute_doctor_count',
    )
    patient_count = fields.Integer(
        string='Patients',
        compute='_compute_patient_count',
    )

    # ── Compute Methods ────────────────────────────────────────────────
    @api.depends('department_ids')
    def _compute_department_count(self):
        for rec in self:
            rec.department_count = len(rec.department_ids)

    @api.depends('room_ids')
    def _compute_room_count(self):
        for rec in self:
            rec.room_count = len(rec.room_ids)

    def _compute_doctor_count(self):
        for rec in self:
            rec.doctor_count = self.env['hospital.doctor'].search_count(
                [('hospital_id', '=', rec.id)]
            )

    def _compute_patient_count(self):
        for rec in self:
            rec.patient_count = self.env['hospital.patient'].search_count(
                [('hospital_id', '=', rec.id)]
            )

    # ── SQL Constraints ────────────────────────────────────────────────
    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Hospital code must be unique!'),
        ('name_uniq', 'unique(name)', 'Hospital name must be unique!'),
    ]

    # ── Python Constraints ─────────────────────────────────────────────
    @api.constrains('email')
    def _check_email(self):
        for rec in self:
            if rec.email and '@' not in rec.email:
                raise ValidationError(_('Please enter a valid email address.'))

    # ── Smart Button Actions ───────────────────────────────────────────
    def action_view_departments(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Departments'),
            'res_model': 'hospital.department',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {'default_hospital_id': self.id},
        }

    def action_view_doctors(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Doctors'),
            'res_model': 'hospital.doctor',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {'default_hospital_id': self.id},
        }

    def action_view_patients(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Patients'),
            'res_model': 'hospital.patient',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {'default_hospital_id': self.id},
        }

    def action_view_rooms(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Rooms'),
            'res_model': 'hospital.room',
            'view_mode': 'list,form',
            'domain': [('hospital_id', '=', self.id)],
            'context': {'default_hospital_id': self.id},
        }
