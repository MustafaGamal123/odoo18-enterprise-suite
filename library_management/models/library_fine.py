# -*- coding: utf-8 -*-
# models/library_fine.py
# Fine model — records financial penalties for overdue returns.
# Tracks payment state and provides partial payment support.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import date


class LibraryFine(models.Model):
    """
    Library Fine model.
    Auto-created when a borrow record is returned late.
    Supports full and partial payment tracking.
    """
    _name = 'library.fine'
    _description = 'Library Fine'
    _order = 'create_date desc'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Reference ─────────────────────────────────────────────────────────────
    name = fields.Char(
        string='Fine Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        index=True,
        tracking=True,
    )

    # ── Relations ─────────────────────────────────────────────────────────────
    borrow_id = fields.Many2one(
        comodel_name='library.borrow',
        string='Borrow Record',
        required=True,
        ondelete='cascade',
        index=True,
        tracking=True,
    )
    member_id = fields.Many2one(
        comodel_name='library.member',
        string='Member',
        required=True,
        index=True,
        tracking=True,
        ondelete='restrict',
    )

    # ── Financial ─────────────────────────────────────────────────────────────
    amount = fields.Float(
        string='Fine Amount (EGP)',
        required=True,
        digits=(10, 2),
        tracking=True,
        help='Total fine amount calculated from overdue days.',
    )
    paid_amount = fields.Float(
        string='Amount Paid (EGP)',
        default=0.0,
        digits=(10, 2),
        tracking=True,
    )
    balance_amount = fields.Float(
        string='Balance Due (EGP)',
        compute='_compute_balance',
        store=True,
        digits=(10, 2),
    )
    payment_date = fields.Date(
        string='Payment Date',
        copy=False,
        tracking=True,
    )

    # ── State ─────────────────────────────────────────────────────────────────
    state = fields.Selection(
        selection=[
            ('pending', 'Pending'),
            ('partial', 'Partially Paid'),
            ('paid', 'Fully Paid'),
            ('waived', 'Waived'),
        ],
        string='Payment Status',
        default='pending',
        required=True,
        tracking=True,
        compute='_compute_state',
        store=True,
    )

    # ── Related fields ─────────────────────────────────────────────────────────
    book_id = fields.Many2one(
        string='Book',
        related='borrow_id.book_id',
        store=True,
        readonly=True,
    )
    days_overdue = fields.Integer(
        string='Days Overdue',
        related='borrow_id.days_overdue',
        readonly=True,
    )

    notes = fields.Text(
        string='Notes / Reason',
    )

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)',
         'Fine reference must be unique.'),
        ('amount_positive', 'CHECK(amount >= 0)',
         'Fine amount cannot be negative.'),
        ('paid_amount_positive', 'CHECK(paid_amount >= 0)',
         'Paid amount cannot be negative.'),
    ]

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('paid_amount', 'amount')
    def _check_paid_amount(self):
        """Paid amount cannot exceed the total fine amount."""
        for rec in self:
            if rec.paid_amount > rec.amount:
                raise ValidationError(
                    _('Paid amount (%.2f) cannot exceed the fine amount (%.2f).')
                    % (rec.paid_amount, rec.amount)
                )

    # ── Computed Methods ──────────────────────────────────────────────────────
    @api.depends('amount', 'paid_amount')
    def _compute_balance(self):
        """Calculate outstanding balance."""
        for rec in self:
            rec.balance_amount = rec.amount - rec.paid_amount

    @api.depends('paid_amount', 'amount', 'notes')
    def _compute_state(self):
        """
        Derive payment state from amounts.
        - paid_amount == 0         → pending
        - 0 < paid_amount < amount → partial
        - paid_amount >= amount    → paid
        """
        for rec in self:
            if rec.state == 'waived':
                continue  # Don't override a waived fine
            if rec.paid_amount <= 0:
                rec.state = 'pending'
            elif rec.paid_amount < rec.amount:
                rec.state = 'partial'
            else:
                rec.state = 'paid'

    # ── ORM Overrides ─────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-generate fine reference on creation."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'library.fine.sequence'
                ) or 'New'
        return super().create(vals_list)

    # ── Business Actions ──────────────────────────────────────────────────────
    def action_pay_full(self):
        """Mark fine as fully paid."""
        for rec in self:
            if rec.state == 'paid':
                raise UserError(_('Fine is already paid.'))
            rec.paid_amount = rec.amount
            rec.payment_date = date.today()

    def action_waive(self):
        """Waive the fine (manager only)."""
        for rec in self:
            if rec.state in ('paid', 'waived'):
                raise UserError(_('Cannot waive a paid or already-waived fine.'))
            rec.state = 'waived'
            rec.notes = (rec.notes or '') + f'\n[Waived on {date.today()} by {self.env.user.name}]'

    def action_print_fine_report(self):
        """Print QWeb fine report."""
        self.ensure_one()
        return self.env.ref(
            'library_management.action_report_fine'
        ).report_action(self)
