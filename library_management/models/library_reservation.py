# -*- coding: utf-8 -*-
# models/library_reservation.py
# Reservation model — allows members to reserve unavailable books.
# Implements a priority queue: reservations are confirmed in order
# when a copy becomes available.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import date, timedelta

# Reservation expires after 7 days if not fulfilled
RESERVATION_EXPIRY_DAYS = 7


class LibraryReservation(models.Model):
    """
    Library Reservation model.
    Members can reserve a book that is currently fully borrowed.
    When a copy is returned, the highest-priority pending reservation is notified.
    """
    _name = 'library.reservation'
    _description = 'Library Book Reservation'
    _order = 'priority desc, reservation_date asc'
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

    # ── Dates ─────────────────────────────────────────────────────────────────
    reservation_date = fields.Date(
        string='Reservation Date',
        required=True,
        default=fields.Date.today,
        tracking=True,
    )
    expiry_date = fields.Date(
        string='Expiry Date',
        required=True,
        tracking=True,
        help='Reservation is automatically cancelled after this date.',
    )

    # ── Priority Queue ────────────────────────────────────────────────────────
    priority = fields.Selection(
        selection=[
            ('0', 'Normal'),
            ('1', 'High'),
            ('2', 'Urgent'),
        ],
        string='Priority',
        default='0',
        help='Higher priority reservations are fulfilled first.',
    )

    # ── State ─────────────────────────────────────────────────────────────────
    state = fields.Selection(
        selection=[
            ('pending', 'Pending'),
            ('confirmed', 'Book Available — Notified'),
            ('fulfilled', 'Fulfilled'),
            ('cancelled', 'Cancelled'),
            ('expired', 'Expired'),
        ],
        string='Status',
        default='pending',
        required=True,
        tracking=True,
    )

    notes = fields.Text(
        string='Notes',
    )

    # ── Related ───────────────────────────────────────────────────────────────
    book_state = fields.Selection(
        related='book_id.state',
        string='Book Status',
        readonly=True,
    )
    member_state = fields.Selection(
        related='member_id.state',
        string='Member Status',
        readonly=True,
    )

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)',
         'Reservation reference must be unique.'),
        ('one_active_reservation',
         'UNIQUE(book_id, member_id, state)',
         'A member can only have one active reservation per book.'),
    ]

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('expiry_date', 'reservation_date')
    def _check_expiry_date(self):
        """Expiry date must be after reservation date."""
        for rec in self:
            if rec.expiry_date and rec.reservation_date:
                if rec.expiry_date <= rec.reservation_date:
                    raise ValidationError(
                        _('Expiry date must be after the reservation date.')
                    )

    # ── ORM Overrides ─────────────────────────────────────────────────────────
    @api.model_create_multi
    def create(self, vals_list):
        """Auto-generate reservation sequence and set expiry_date."""
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'library.reservation.sequence'
                ) or 'New'
            if not vals.get('expiry_date'):
                res_date = fields.Date.from_string(
                    vals.get('reservation_date', str(date.today()))
                )
                vals['expiry_date'] = str(
                    res_date + timedelta(days=RESERVATION_EXPIRY_DAYS)
                )
        return super().create(vals_list)

    # ── Business Logic ────────────────────────────────────────────────────────
    def action_confirm(self):
        """Confirm the reservation (mark book as notified/available)."""
        for rec in self:
            if rec.state != 'pending':
                raise UserError(_('Only pending reservations can be confirmed.'))
            rec.state = 'confirmed'

    def action_fulfill(self):
        """
        Fulfill reservation: member has picked up the book.
        Creates a borrow record automatically.
        """
        for rec in self:
            if rec.state not in ('pending', 'confirmed'):
                raise UserError(
                    _('Only pending or confirmed reservations can be fulfilled.')
                )
            if not rec.book_id.is_available:
                raise UserError(
                    _('The book "%s" is not available.') % rec.book_id.name
                )

            # Create borrow record
            self.env['library.borrow'].create({
                'book_id': rec.book_id.id,
                'member_id': rec.member_id.id,
                'borrow_date': date.today(),
                'due_date': date.today() + timedelta(days=14),
                'state': 'borrowed',
            })
            rec.state = 'fulfilled'

    def action_cancel(self):
        """Cancel the reservation."""
        for rec in self:
            if rec.state in ('fulfilled', 'cancelled'):
                raise UserError(
                    _('Cannot cancel a %s reservation.') % rec.state
                )
            rec.state = 'cancelled'

    def action_expire_reservations(self):
        """
        Cron-callable: expire reservations past their expiry date.
        Called daily by the scheduled action.
        """
        today = date.today()
        expired = self.search([
            ('state', 'in', ('pending', 'confirmed')),
            ('expiry_date', '<', today),
        ])
        expired.write({'state': 'expired'})
