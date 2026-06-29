# -*- coding: utf-8 -*-
"""
Department Model
================
Hospital departments (e.g. Cardiology, Orthopedics, etc.)
Each department belongs to a hospital and has multiple doctors.
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Department(models.Model):
    _name = 'hospital.department'
    _description = 'Hospital Department'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'name asc'

    name = fields.Char(
        string='Department Name',
        required=True,
        tracking=True,
        index=True,
    )
    code = fields.Char(string='Code', required=True, copy=False)
    hospital_id = fields.Many2one(
        'hospital.hospital',
        string='Hospital',
        required=True,
        tracking=True,
        ondelete='cascade',
    )
    head_doctor_id = fields.Many2one(
        'hospital.doctor',
        string='Head of Department',
        tracking=True,
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True, tracking=True)
    color = fields.Integer(string='Color Index')

    # ── Relational ─────────────────────────────────────────────────────
    doctor_ids = fields.One2many(
        'hospital.doctor',
        'department_id',
        string='Doctors',
    )

    # ── Computed ───────────────────────────────────────────────────────
    doctor_count = fields.Integer(
        string='Doctors',
        compute='_compute_doctor_count',
        store=True,
    )

    @api.depends('doctor_ids')
    def _compute_doctor_count(self):
        for rec in self:
            rec.doctor_count = len(rec.doctor_ids)

    # ── SQL Constraints ────────────────────────────────────────────────
    _sql_constraints = [
        (
            'code_hospital_uniq',
            'unique(code, hospital_id)',
            'Department code must be unique per hospital!',
        ),
    ]

    def action_view_doctors(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Doctors'),
            'res_model': 'hospital.doctor',
            'view_mode': 'list,form',
            'domain': [('department_id', '=', self.id)],
            'context': {'default_department_id': self.id},
        }
