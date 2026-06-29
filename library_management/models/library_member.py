# -*- coding: utf-8 -*-
# models/library_member.py
# Library Member model.
# Tracks registered library members, their membership status, borrow limits,
# outstanding fines, and membership card details.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import date


class LibraryMember(models.Model):
    """
    Library Member model.
    Each member corresponds to a person registered with the library,
    optionally linked to a res.partner record for address / email reuse.
    """
    _name = 'library.member'
    _description = 'Library Member'
    _order = 'name'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Identity ──────────────────────────────────────────────────────────────
    name = fields.Char(
        string='Full Name',
        required=True,
        index=True,
        tracking=True,
    )
    member_id = fields.Char(
        string='Member ID',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        index=True,
        tracking=True,
        help='Auto-generated unique member identifier.',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Linked Contact',
        ondelete='set null',
        help='Link to an existing Odoo contact to reuse address / email.',
    )
    photo = fields.Image(
        string='Member Photo',
        max_width=256,
        max_height=256,
    )

    # ── Contact Details ───────────────────────────────────────────────────────
    email = fields.Char(
        string='Email',
        required=True,
        tracking=True,
    )
    phone = fields.Char(
        string='Phone',
        tracking=True,
    )
    address = fields.Text(
        string='Address',
    )
    national_id = fields.Char(
        string='National ID / Passport',
        copy=False,
        help='Government-issued ID number for identity verification.',
    )
    gender = fields.Selection(
        selection=[
            ('male', 'Male'),
            ('female', 'Female'),
            ('other', 'Other'),
        ],
        string='Gender',
    )
    date_of_birth = fields.Date(
        string='Date of Birth',
    )

    # ── Membership Details ────────────────────────────────────────────────────
    membership_date = fields.Date(
        string='Membership Start',
        default=fields.Date.today,
        required=True,
        tracking=True,
    )
    expiry_date = fields.Date(
        string='Membership Expiry',
        required=True,
        tracking=True,
        help='Date when the membership expires.',
    )
    state = fields.Selection(
        selection=[
            ('active', 'Active'),
            ('suspended', 'Suspended'),
            ('expired', 'Expired'),
        ],
        string='Status',
        default='active',
        required=True,
        tracking=True,
        compute='_compute_state',
        store=True,
        help='Computed from expiry date and any manual suspension.',
    )
    manual_suspended = fields.Boolean(
        string='Manually Suspended',
        default=False,
        tracking=True,
        help='Admin can manually suspend a member regardless of expiry.',
    )
    max_borrow_limit = fields.Integer(
        string='Max Books Allowed',
        default=5,
        required=True,
        help='Maximum number of books this member can borrow simultaneously.',
    )
    membership_type = fields.Selection(
        selection=[
            ('standard', 'Standard'),
            ('student', 'Student'),
            ('premium', 'Premium'),
            ('staff', 'Staff'),
        ],
        string='Membership Type',
        default='standard',
        required=True,
    )
    notes = fields.Text(
        string='Internal Notes',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
    )

    # ── Related Records ───────────────────────────────────────────────────────
    borrow_ids = fields.One2many(
        comodel_name='library.borrow',
        inverse_name='member_id',
        string='Borrow History',
    )
    reservation_ids = fields.One2many(
        comodel_name='library.reservation',
        inverse_name='member_id',
        string='Reservations',
    )
    fine_ids = fields.One2many(
        comodel_name='library.fine',
        inverse_name='member_id',
        string='Fines',
    )

    # ── Computed Counts ───────────────────────────────────────────────────────
    active_borrows_count = fields.Integer(
        string='Active Borrows',
        compute='_compute_borrow_stats',
        store=True,
    )
    total_borrows_count = fields.Integer(
        string='Total Borrows',
        compute='_compute_borrow_stats',
        store=True,
    )
    total_fines = fields.Float(
        string='Total Fines (EGP)',
        compute='_compute_fine_stats',
        store=True,
    )
    outstanding_fines = fields.Float(
        string='Outstanding Fines (EGP)',
        compute='_compute_fine_stats',
        store=True,
        help='Unpaid fine balance.',
    )
    reservation_count = fields.Integer(
        string='Reservations',
        compute='_compute_reservation_count',
        store=True,
    )

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('member_id_unique', 'UNIQUE(member_id)',
         'Member ID must be unique.'),
        ('email_unique', 'UNIQUE(email)',
         'A member with this email already exists.'),
        ('max_borrow_positive', 'CHECK(max_borrow_limit > 0)',
         'Max borrow limit must be at least 1.'),
    ]

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('membership_date', 'expiry_date')
    def _check_dates(self):
        """Expiry date must be after membership start date."""
        for member in self:
            if member.expiry_date and member.membership_date:
                if member.expiry_date <= member.membership_date:
                    raise ValidationError(
                        _('Membership expiry date must be after the start date.')
                    )

    # ── Computed Methods ──────────────────────────────────────────────────────
    @api.depends('expiry_date', 'manual_suspended')
    def _compute_state(self):
        """
        Compute membership state:
        - suspended if manually_suspended is True
        - expired if expiry_date is in the past
        - active otherwise
        """
        today = date.today()
        for member in self:
            if member.manual_suspended:
                member.state = 'suspended'
            elif member.expiry_date and member.expiry_date < today:
                member.state = 'expired'
            else:
                member.state = 'active'

    @api.depends('borrow_ids', 'borrow_ids.state')
    def _compute_borrow_stats(self):
        """Count total and active borrows for this member."""
        for member in self:
            member.total_borrows_count = len(member.borrow_ids)
            member.active_borrows_count = len(
                member.borrow_ids.filtered(
                    lambda b: b.state in ('borrowed', 'overdue')
                )
            )

    @api.depends('fine_ids', 'fine_ids.amount', 'fine_ids.state')
    def _compute_fine_stats(self):
        """Sum total and outstanding (unpaid) fines."""
        for member in self:
            member.total_fines = sum(member.fine_ids.mapped('amount'))
            member.outstanding_fines = sum(
                member.fine_ids.filtered(
                    lambda f: f.state in ('pending', 'partial')
                ).mapped('balance_amount')
            )

    @api.depends('reservation_ids', 'reservation_ids.state')
    def _compute_reservation_count(self):
        """Count active reservations."""
        for member in self:
            member.reservation_count = len(
                member.reservation_ids.filtered(
                    lambda r: r.state in ('pending', 'confirmed')
                )
            )

    # ── ORM Overrides ─────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-assign sequential Member ID on creation."""
        for vals in vals_list:
            if vals.get('member_id', 'New') == 'New':
                vals['member_id'] = self.env['ir.sequence'].next_by_code(
                    'library.member.sequence'
                ) or 'New'
        return super().create(vals_list)

    # ── Action Methods ────────────────────────────────────────────────────────
    def action_view_borrows(self):
        """Smart button — navigate to member's borrow history."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Borrow History'),
            'res_model': 'library.borrow',
            'view_mode': 'list,form',
            'domain': [('member_id', '=', self.id)],
            'context': {'default_member_id': self.id},
        }

    def action_view_reservations(self):
        """Smart button — navigate to member's reservations."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reservations'),
            'res_model': 'library.reservation',
            'view_mode': 'list,form',
            'domain': [('member_id', '=', self.id)],
            'context': {'default_member_id': self.id},
        }

    def action_view_fines(self):
        """Smart button — navigate to member's fines."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Fines'),
            'res_model': 'library.fine',
            'view_mode': 'list,form',
            'domain': [('member_id', '=', self.id)],
            'context': {'default_member_id': self.id},
        }

    def action_suspend(self):
        """Manually suspend a member's account."""
        self.ensure_one()
        self.manual_suspended = True

    def action_activate(self):
        """Re-activate a suspended member."""
        self.ensure_one()
        self.manual_suspended = False

    def action_print_library_card(self):
        """Print the library membership card PDF."""
        self.ensure_one()
        return self.env.ref(
            'library_management.action_report_library_card'
        ).report_action(self)
