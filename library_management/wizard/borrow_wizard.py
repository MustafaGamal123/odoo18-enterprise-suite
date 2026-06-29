# -*- coding: utf-8 -*-
# wizard/borrow_wizard.py
# Transient model (wizard) for processing a book borrow transaction.
# Opened from the book form via the "Borrow Book" button.
# Collects member + due date, then creates a library.borrow record.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import date, timedelta

DEFAULT_LOAN_DAYS = 14


class LibraryBorrowWizard(models.TransientModel):
    """
    Borrow Wizard (TransientModel).
    Quick-borrow dialog opened from the book catalogue.
    Creates a library.borrow record and confirms it in one step.
    """
    _name = 'library.borrow.wizard'
    _description = 'Library Borrow Wizard'

    # ── Fields ────────────────────────────────────────────────────────────────
    book_id = fields.Many2one(
        comodel_name='library.book',
        string='Book',
        required=True,
        domain=[('state', '=', 'available')],
        help='Select the book to borrow.',
    )
    member_id = fields.Many2one(
        comodel_name='library.member',
        string='Member',
        required=True,
        domain=[('state', '=', 'active')],
        help='Select the member borrowing this book.',
    )
    borrow_date = fields.Date(
        string='Borrow Date',
        required=True,
        default=fields.Date.today,
    )
    due_date = fields.Date(
        string='Due Date',
        required=True,
        default=lambda self: date.today() + timedelta(days=DEFAULT_LOAN_DAYS),
    )
    notes = fields.Text(
        string='Notes',
    )

    # ── Computed Info ─────────────────────────────────────────────────────────
    book_available = fields.Boolean(
        string='Book Available',
        compute='_compute_book_info',
    )
    member_active_borrows = fields.Integer(
        string='Active Borrows',
        compute='_compute_member_info',
    )
    member_borrow_limit = fields.Integer(
        string='Borrow Limit',
        related='member_id.max_borrow_limit',
    )

    # ── Onchange Methods ──────────────────────────────────────────────────────
    @api.onchange('borrow_date')
    def _onchange_borrow_date(self):
        """Update due_date when borrow_date changes."""
        if self.borrow_date:
            self.due_date = self.borrow_date + timedelta(days=DEFAULT_LOAN_DAYS)

    @api.onchange('book_id')
    def _onchange_book_id(self):
        """Warn if the book is not available."""
        if self.book_id and not self.book_id.is_available:
            return {
                'warning': {
                    'title': _('Book Not Available'),
                    'message': _(
                        '"%s" has no available copies.'
                    ) % self.book_id.name,
                }
            }

    # ── Computed ──────────────────────────────────────────────────────────────
    @api.depends('book_id')
    def _compute_book_info(self):
        for wiz in self:
            wiz.book_available = wiz.book_id.is_available if wiz.book_id else False

    @api.depends('member_id')
    def _compute_member_info(self):
        for wiz in self:
            wiz.member_active_borrows = (
                wiz.member_id.active_borrows_count if wiz.member_id else 0
            )

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('due_date', 'borrow_date')
    def _check_dates(self):
        for wiz in self:
            if wiz.due_date <= wiz.borrow_date:
                raise ValidationError(
                    _('Due date must be after the borrow date.')
                )

    # ── Action ────────────────────────────────────────────────────────────────
    def action_confirm_borrow(self):
        """
        Validate inputs and create + confirm a library.borrow record.
        Returns an action to open the newly created borrow record.
        """
        self.ensure_one()

        # Validate member
        if self.member_id.state != 'active':
            raise UserError(
                _('Member "%s" is not active.') % self.member_id.name
            )
        if self.member_id.active_borrows_count >= self.member_id.max_borrow_limit:
            raise UserError(
                _('Member "%s" has reached the borrow limit of %d books.')
                % (self.member_id.name, self.member_id.max_borrow_limit)
            )

        # Validate book
        if not self.book_id.is_available:
            raise UserError(
                _('No available copies of "%s".') % self.book_id.name
            )

        # Create borrow record
        borrow = self.env['library.borrow'].create({
            'book_id': self.book_id.id,
            'member_id': self.member_id.id,
            'borrow_date': self.borrow_date,
            'due_date': self.due_date,
            'notes': self.notes,
        })

        # Confirm the borrow
        borrow.action_borrow()

        # Return action to show the new record
        return {
            'type': 'ir.actions.act_window',
            'name': _('Borrow Record'),
            'res_model': 'library.borrow',
            'res_id': borrow.id,
            'view_mode': 'form',
            'target': 'current',
        }
