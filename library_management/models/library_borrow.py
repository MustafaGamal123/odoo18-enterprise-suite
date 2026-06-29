# -*- coding: utf-8 -*-
# models/library_borrow.py
# Borrow Record model — tracks each borrowing transaction.
# Handles: borrow workflow, overdue detection, fine auto-creation,
# return processing, and email notifications.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import date, timedelta

# Default loan period in days
DEFAULT_LOAN_DAYS = 14
# Fine rate per overdue day (in EGP or configured currency)
FINE_RATE_PER_DAY = 5.0


class LibraryBorrow(models.Model):
    """
    Library Borrow Record.
    Created each time a member borrows a book.
    Tracks due dates, return, and triggers fine creation on late returns.
    """
    _name = 'library.borrow'
    _description = 'Library Borrow Record'
    _order = 'borrow_date desc, name desc'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Reference ─────────────────────────────────────────────────────────────
    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        index=True,
        tracking=True,
    )

    # ── Core Fields ───────────────────────────────────────────────────────────
    book_id = fields.Many2one(
        comodel_name='library.book',
        string='Book',
        required=True,
        index=True,
        tracking=True,
        ondelete='restrict',
    )
    member_id = fields.Many2one(
        comodel_name='library.member',
        string='Member',
        required=True,
        index=True,
        tracking=True,
        ondelete='restrict',
    )
    librarian_id = fields.Many2one(
        comodel_name='res.users',
        string='Processed By',
        default=lambda self: self.env.user,
        tracking=True,
    )

    # ── Dates ─────────────────────────────────────────────────────────────────
    borrow_date = fields.Date(
        string='Borrow Date',
        required=True,
        default=fields.Date.today,
        tracking=True,
    )
    due_date = fields.Date(
        string='Due Date',
        required=True,
        tracking=True,
        help='Date by which the book must be returned.',
    )
    return_date = fields.Date(
        string='Return Date',
        copy=False,
        tracking=True,
        help='Actual date the book was returned.',
    )

    # ── State ─────────────────────────────────────────────────────────────────
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('borrowed', 'Borrowed'),
            ('returned', 'Returned'),
            ('overdue', 'Overdue'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
    )

    # ── Computed Fields ───────────────────────────────────────────────────────
    days_borrowed = fields.Integer(
        string='Days Borrowed',
        compute='_compute_days',
        store=True,
        help='Total number of days the book was/has been borrowed.',
    )
    days_overdue = fields.Integer(
        string='Days Overdue',
        compute='_compute_days',
        store=True,
        help='Number of days past the due date.',
    )
    is_overdue = fields.Boolean(
        string='Is Overdue',
        compute='_compute_days',
        store=True,
    )
    fine_amount = fields.Float(
        string='Fine Amount (EGP)',
        compute='_compute_fine_amount',
        store=True,
        digits=(10, 2),
        help='Calculated fine based on overdue days × rate.',
    )

    # ── Fine record ───────────────────────────────────────────────────────────
    fine_id = fields.Many2one(
        comodel_name='library.fine',
        string='Fine Record',
        readonly=True,
        copy=False,
        help='Auto-created fine record on late return.',
    )

    # ── Related (read-only display) ───────────────────────────────────────────
    book_isbn = fields.Char(
        string='ISBN',
        related='book_id.isbn',
        readonly=True,
    )
    member_email = fields.Char(
        string='Member Email',
        related='member_id.email',
        readonly=True,
    )
    notes = fields.Text(
        string='Notes',
    )

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)',
         'Borrow reference must be unique.'),
    ]

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('due_date', 'borrow_date')
    def _check_due_date(self):
        """Due date must be after borrow date."""
        for rec in self:
            if rec.due_date and rec.borrow_date:
                if rec.due_date <= rec.borrow_date:
                    raise ValidationError(
                        _('Due date must be after the borrow date.')
                    )

    @api.constrains('return_date', 'borrow_date')
    def _check_return_date(self):
        """Return date must be on or after borrow date."""
        for rec in self:
            if rec.return_date and rec.borrow_date:
                if rec.return_date < rec.borrow_date:
                    raise ValidationError(
                        _('Return date cannot be before the borrow date.')
                    )

    # ── Onchange Methods ──────────────────────────────────────────────────────
    @api.onchange('book_id')
    def _onchange_book_id(self):
        """Warn if the selected book has no available copies."""
        if self.book_id and not self.book_id.is_available:
            return {
                'warning': {
                    'title': _('Book Not Available'),
                    'message': _(
                        'The book "%s" has no available copies at this time.'
                    ) % self.book_id.name,
                }
            }

    @api.onchange('borrow_date')
    def _onchange_borrow_date(self):
        """Auto-set due_date = borrow_date + DEFAULT_LOAN_DAYS."""
        if self.borrow_date:
            self.due_date = self.borrow_date + timedelta(days=DEFAULT_LOAN_DAYS)

    # ── Computed Methods ──────────────────────────────────────────────────────
    @api.depends('borrow_date', 'due_date', 'return_date', 'state')
    def _compute_days(self):
        """Calculate days_borrowed, days_overdue and is_overdue."""
        today = date.today()
        for rec in self:
            end_date = rec.return_date or today
            if rec.borrow_date:
                rec.days_borrowed = (end_date - rec.borrow_date).days
            else:
                rec.days_borrowed = 0

            if rec.due_date:
                overdue = (end_date - rec.due_date).days
                rec.days_overdue = max(0, overdue)
                rec.is_overdue = overdue > 0 and rec.state != 'returned'
            else:
                rec.days_overdue = 0
                rec.is_overdue = False

    @api.depends('days_overdue')
    def _compute_fine_amount(self):
        """Fine = days_overdue × FINE_RATE_PER_DAY."""
        for rec in self:
            rec.fine_amount = rec.days_overdue * FINE_RATE_PER_DAY

    # ── ORM Overrides ─────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-generate borrow reference sequence on creation."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'library.borrow.sequence'
                ) or 'New'
        return super().create(vals_list)

    # ── Business Logic Actions ────────────────────────────────────────────────
    def action_borrow(self):
        """
        Confirm borrow:
        1. Validate member is active and within borrow limit
        2. Validate book has available copies
        3. Transition state → borrowed
        4. Send confirmation email
        """
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_('Only draft records can be confirmed.'))

            # Member checks
            member = rec.member_id
            if member.state != 'active':
                raise UserError(
                    _('Member "%s" is not active (status: %s). '
                      'Cannot borrow books.') % (member.name, member.state)
                )
            if member.active_borrows_count >= member.max_borrow_limit:
                raise UserError(
                    _('Member "%s" has reached the maximum borrow limit of %d books.')
                    % (member.name, member.max_borrow_limit)
                )

            # Book availability
            book = rec.book_id
            if not book.is_available:
                raise UserError(
                    _('No available copies of "%s".') % book.name
                )
            if rec.due_date and rec.borrow_date and rec.due_date <= rec.borrow_date:
                raise UserError(_('Due date must be after the borrow date.'))

            rec.state = 'borrowed'

            # Send borrow confirmation email
            template = self.env.ref(
                'library_management.email_template_borrow_confirmation',
                raise_if_not_found=False
            )
            if template:
                template.send_mail(rec.id, force_send=True)

    def action_return(self):
        """
        Process book return:
        1. Set return_date = today
        2. Transition state → returned
        3. If overdue: auto-create fine
        4. Check if pending reservations exist → notify next in queue
        5. Send return confirmation email
        """
        for rec in self:
            if rec.state not in ('borrowed', 'overdue'):
                raise UserError(
                    _('Only borrowed or overdue records can be returned.')
                )

            rec.return_date = date.today()
            rec.state = 'returned'

            # Auto-create fine if overdue
            if rec.days_overdue > 0:
                rec._create_fine()

            # Notify next reservation in queue
            rec._notify_next_reservation()

            # Send return email
            template = self.env.ref(
                'library_management.email_template_return_confirmation',
                raise_if_not_found=False
            )
            if template:
                template.send_mail(rec.id, force_send=True)

    def action_cancel(self):
        """Cancel a draft borrow record."""
        for rec in self:
            if rec.state not in ('draft',):
                raise UserError(_('Only draft records can be cancelled.'))
            rec.state = 'cancelled'

    def action_mark_overdue(self):
        """
        Cron-callable: mark all borrowed records past due_date as overdue.
        Called daily by the scheduled action.
        """
        today = date.today()
        overdue_records = self.search([
            ('state', '=', 'borrowed'),
            ('due_date', '<', today),
        ])
        overdue_records.write({'state': 'overdue'})

        # Send overdue notification emails
        template = self.env.ref(
            'library_management.email_template_overdue_notice',
            raise_if_not_found=False
        )
        if template:
            for rec in overdue_records:
                template.send_mail(rec.id, force_send=True)

    # ── Internal Helpers ──────────────────────────────────────────────────────
    def _create_fine(self):
        """Create a library.fine record for this overdue borrow."""
        self.ensure_one()
        if self.fine_id:
            return  # Fine already created
        fine = self.env['library.fine'].create({
            'borrow_id': self.id,
            'member_id': self.member_id.id,
            'amount': self.fine_amount,
        })
        self.fine_id = fine

    def _notify_next_reservation(self):
        """
        After a return, check if there are pending reservations for this book.
        Notify the member with the highest-priority reservation.
        """
        self.ensure_one()
        pending = self.env['library.reservation'].search([
            ('book_id', '=', self.book_id.id),
            ('state', '=', 'pending'),
        ], order='priority desc, reservation_date asc', limit=1)

        if pending:
            pending.state = 'confirmed'
            template = self.env.ref(
                'library_management.email_template_reservation_available',
                raise_if_not_found=False
            )
            if template:
                template.send_mail(pending.id, force_send=True)

    # ── Report Actions ────────────────────────────────────────────────────────
    def action_print_receipt(self):
        """Print QWeb borrow receipt."""
        self.ensure_one()
        return self.env.ref(
            'library_management.action_report_borrow_receipt'
        ).report_action(self)
