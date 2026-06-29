# -*- coding: utf-8 -*-
"""
Room Model
==========
Hospital rooms with type, floor, capacity, and availability tracking.
Supports admission workflow (occupied / available).
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Room(models.Model):
    _name = 'hospital.room'
    _description = 'Hospital Room'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'name'

    name = fields.Char(string='Room Name / Number', required=True, tracking=True, index=True)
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
        tracking=True,
    )
    room_type = fields.Selection(
        [
            ('general', 'General Ward'),
            ('private', 'Private Room'),
            ('icu', 'ICU'),
            ('operation', 'Operation Theater'),
            ('emergency', 'Emergency'),
            ('lab', 'Laboratory'),
            ('consultation', 'Consultation'),
            ('other', 'Other'),
        ],
        string='Room Type',
        default='general',
        required=True,
        tracking=True,
    )
    floor = fields.Integer(string='Floor', default=1)
    capacity = fields.Integer(string='Capacity (Beds)', default=1)
    cost_per_day = fields.Float(string='Cost per Day', digits=(12, 2))
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
    )
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True, tracking=True)
    color = fields.Integer(string='Color Index')

    # ── Availability ───────────────────────────────────────────────────
    state = fields.Selection(
        [
            ('available', 'Available'),
            ('occupied', 'Occupied'),
            ('maintenance', 'Under Maintenance'),
            ('reserved', 'Reserved'),
        ],
        string='Status',
        default='available',
        tracking=True,
        copy=False,
    )

    # ── Computed ───────────────────────────────────────────────────────
    admission_count = fields.Integer(
        string='Admissions',
        compute='_compute_admission_count',
    )
    current_patient_id = fields.Many2one(
        'hospital.patient',
        string='Current Patient',
        compute='_compute_current_patient',
        store=True,
    )

    def _compute_admission_count(self):
        for rec in self:
            rec.admission_count = self.env['hospital.admission'].search_count(
                [('room_id', '=', rec.id)]
            )

    @api.depends('state')
    def _compute_current_patient(self):
        for rec in self:
            if rec.state == 'occupied':
                admission = self.env['hospital.admission'].search(
                    [('room_id', '=', rec.id), ('state', '=', 'admitted')],
                    limit=1,
                )
                rec.current_patient_id = admission.patient_id if admission else False
            else:
                rec.current_patient_id = False

    # ── Constraints ────────────────────────────────────────────────────
    @api.constrains('capacity')
    def _check_capacity(self):
        for rec in self:
            if rec.capacity < 1:
                raise ValidationError(_('Room capacity must be at least 1.'))

    @api.constrains('cost_per_day')
    def _check_cost(self):
        for rec in self:
            if rec.cost_per_day < 0:
                raise ValidationError(_('Cost per day cannot be negative.'))

    _sql_constraints = [
        (
            'name_hospital_uniq',
            'unique(name, hospital_id)',
            'Room name must be unique per hospital!',
        ),
    ]

    # ── Workflow ───────────────────────────────────────────────────────
    def action_set_available(self):
        self.write({'state': 'available'})

    def action_set_occupied(self):
        self.write({'state': 'occupied'})

    def action_set_maintenance(self):
        self.write({'state': 'maintenance'})

    def action_view_admissions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Admissions'),
            'res_model': 'hospital.admission',
            'view_mode': 'list,form',
            'domain': [('room_id', '=', self.id)],
            'context': {'default_room_id': self.id},
        }
