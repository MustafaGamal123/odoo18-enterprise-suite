# -*- coding: utf-8 -*-
# wizard/return_wizard.py
# Transient model (wizard) for processing a book return transaction.
# Opened from the borrow record or book form.
# Sets return date, transitions state, auto-creates fine if overdue.

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date


class LibraryReturnWizard(models.TransientModel):
    """
    Return Wizard (TransientModel).
    Provides a clean UI for processing a book return,
    showing fine preview before confirming the return.
    """
    _name = 'library.return.wizard'
    _description = 'Library Return Wizard'

    # ── Fields ────────────────────────────────────────────────────────────────
    borrow_id = fields.Many2one(
        comodel_name='library.borrow',
        string='Borrow Record',
        required=True,
        domain=[('state', 'in', ('borrowed', 'overdue'))],
        help='Select the active borrow record to return.',
    )
    return_date = fields.Date(
        string='Return Date',
        required=True,
        default=fields.Date.today,
    )
    notes = fields.Text(
        string='Return Notes',
    )

    # ── Computed Preview Fields ───────────────────────────────────────────────
    book_id = fields.Many2one(
        comodel_name='library.book',
        string='Book',
        compute='_compute_borrow_info',
    )
    member_id = fields.Many2one(
        comodel_name='library.member',
        string='Member',
        compute='_compute_borrow_info',
    )
    due_date = fields.Date(
        string='Due Date',
        compute='_compute_borrow_info',
    )
    is_overdue = fields.Boolean(
        string='Is Overdue',
        compute='_compute_fine_preview',
    )
    days_overdue = fields.Integer(
        string='Days Overdue',
        compute='_compute_fine_preview',
    )
    estimated_fine = fields.Float(
        string='Estimated Fine (EGP)',
        compute='_compute_fine_preview',
        digits=(10, 2),
    )

    # ── Computed Methods ──────────────────────────────────────────────────────
    @api.depends('borrow_id')
    def _compute_borrow_info(self):
        """Pull book, member, and due_date from the selected borrow."""
        for wiz in self:
            if wiz.borrow_id:
                wiz.book_id = wiz.borrow_id.book_id
                wiz.member_id = wiz.borrow_id.member_id
                wiz.due_date = wiz.borrow_id.due_date
            else:
                wiz.book_id = False
                wiz.member_id = False
                wiz.due_date = False

    @api.depends('borrow_id', 'return_date')
    def _compute_fine_preview(self):
        """Preview fine amount based on return_date vs due_date."""
        FINE_RATE = 5.0
        for wiz in self:
            if wiz.borrow_id and wiz.return_date and wiz.due_date:
                overdue = (wiz.return_date - wiz.due_date).days
                wiz.days_overdue = max(0, overdue)
                wiz.is_overdue = overdue > 0
                wiz.estimated_fine = wiz.days_overdue * FINE_RATE
            else:
                wiz.days_overdue = 0
                wiz.is_overdue = False
                wiz.estimated_fine = 0.0

    # ── Action ────────────────────────────────────────────────────────────────
    def action_confirm_return(self):
        """
        Process the book return:
        1. Update borrow record's return_date
        2. Call action_return() which handles state + fine creation
        """
        self.ensure_one()

        borrow = self.borrow_id
        if borrow.state not in ('borrowed', 'overdue'):
            raise UserError(
                _('This book has already been returned or cancelled.')
            )

        # Override return_date with wizard value
        borrow.return_date = self.return_date
        if self.notes:
            borrow.notes = (borrow.notes or '') + f'\n{self.notes}'

        borrow.action_return()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Borrow Record'),
            'res_model': 'library.borrow',
            'res_id': borrow.id,
            'view_mode': 'form',
            'target': 'current',
        }
