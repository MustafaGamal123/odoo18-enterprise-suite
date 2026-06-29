# -*- coding: utf-8 -*-
# models/library_book.py
# Core book model for the Library Management System.
# Handles: catalogue, copies tracking, availability, ISBN validation,
# borrow/reservation counts, and smart button navigation.

import re
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class LibraryBook(models.Model):
    """
    Central library.book model.
    Represents a unique title in the library catalogue.
    Multiple physical copies are tracked via copies_total / copies_available.
    """
    _name = 'library.book'
    _description = 'Library Book'
    _order = 'name'
    _rec_name = 'name'
    # Activates chatter (messages, followers, activities)
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # ── Identification ────────────────────────────────────────────────────────
    name = fields.Char(
        string='Title',
        required=True,
        index=True,
        tracking=True,
        help='Full title of the book.',
    )
    isbn = fields.Char(
        string='ISBN-13',
        index=True,
        tracking=True,
        help='International Standard Book Number (13-digit ISBN-13).',
    )
    barcode = fields.Char(
        string='Barcode',
        index=True,
        copy=False,
        help='Unique barcode for physical book scanning.',
    )

    # ── Publication Details ───────────────────────────────────────────────────
    edition = fields.Char(
        string='Edition',
        help='Edition or version of the book (e.g., "3rd Edition").',
    )
    year_published = fields.Integer(
        string='Year Published',
        help='Year the book was first or this edition was published.',
    )
    language = fields.Selection(
        selection=[
            ('en', 'English'),
            ('ar', 'Arabic'),
            ('fr', 'French'),
            ('de', 'German'),
            ('es', 'Spanish'),
            ('zh', 'Chinese'),
            ('other', 'Other'),
        ],
        string='Language',
        default='en',
        required=True,
    )
    pages = fields.Integer(
        string='Number of Pages',
        help='Total page count of the book.',
    )
    price = fields.Float(
        string='Purchase Price',
        digits=(10, 2),
        help='Cost price of each copy.',
    )
    description = fields.Text(
        string='Description / Synopsis',
        help='A brief synopsis or description of the book.',
    )
    cover_image = fields.Image(
        string='Cover Image',
        max_width=512,
        max_height=512,
        help='Book cover image.',
    )
    cover_image_small = fields.Image(
        string='Cover (Thumbnail)',
        related='cover_image',
        max_width=128,
        max_height=128,
        store=True,
    )

    # ── Classification ────────────────────────────────────────────────────────
    category_ids = fields.Many2many(
        comodel_name='library.category',
        relation='library_book_category_rel',
        column1='book_id',
        column2='category_id',
        string='Categories',
        help='One or more categories / genres for this book.',
    )
    author_ids = fields.Many2many(
        comodel_name='library.author',
        relation='library_book_author_rel',
        column1='book_id',
        column2='author_id',
        string='Authors',
        help='Author(s) of the book.',
    )
    publisher_id = fields.Many2one(
        comodel_name='library.publisher',
        string='Publisher',
        ondelete='set null',
        index=True,
        help='Publisher of this book.',
    )

    # ── Copy Management ───────────────────────────────────────────────────────
    copies_total = fields.Integer(
        string='Total Copies',
        default=1,
        required=True,
        help='Total number of physical copies owned by the library.',
    )
    copies_available = fields.Integer(
        string='Available Copies',
        compute='_compute_copies_available',
        store=True,
        help='Copies currently available for borrowing.',
    )

    # ── State ─────────────────────────────────────────────────────────────────
    state = fields.Selection(
        selection=[
            ('available', 'Available'),
            ('borrowed', 'Fully Borrowed'),
            ('reserved', 'Reserved'),
            ('lost', 'Lost'),
            ('maintenance', 'Under Maintenance'),
        ],
        string='Status',
        default='available',
        required=True,
        tracking=True,
        compute='_compute_state',
        store=True,
        help='Current availability status of the book.',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Uncheck to archive this book.',
    )

    # ── Rating ────────────────────────────────────────────────────────────────
    rating = fields.Selection(
        selection=[
            ('0', 'Not Rated'),
            ('1', '★ Poor'),
            ('2', '★★ Fair'),
            ('3', '★★★ Good'),
            ('4', '★★★★ Very Good'),
            ('5', '★★★★★ Excellent'),
        ],
        string='Rating',
        default='0',
        help='Reader rating for this book.',
    )

    # ── Related Records ───────────────────────────────────────────────────────
    borrow_ids = fields.One2many(
        comodel_name='library.borrow',
        inverse_name='book_id',
        string='Borrow Records',
    )
    reservation_ids = fields.One2many(
        comodel_name='library.reservation',
        inverse_name='book_id',
        string='Reservations',
    )

    # ── Smart Button Counts ───────────────────────────────────────────────────
    borrow_count = fields.Integer(
        string='Total Borrows',
        compute='_compute_borrow_count',
        store=True,
        help='Total number of times this book has been borrowed.',
    )
    active_borrow_count = fields.Integer(
        string='Active Borrows',
        compute='_compute_borrow_count',
        store=True,
        help='Number of copies currently borrowed.',
    )
    reservation_count = fields.Integer(
        string='Reservations',
        compute='_compute_reservation_count',
        store=True,
    )
    is_available = fields.Boolean(
        string='Is Available',
        compute='_compute_copies_available',
        store=True,
        help='True if at least one copy is available.',
    )

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('isbn_unique', 'UNIQUE(isbn)',
         'A book with this ISBN already exists.'),
        ('barcode_unique', 'UNIQUE(barcode)',
         'A book with this barcode already exists.'),
        ('copies_positive', 'CHECK(copies_total >= 0)',
         'Total copies cannot be negative.'),
    ]

    # ── Python Constraints ────────────────────────────────────────────────────
    @api.constrains('isbn')
    def _check_isbn(self):
        """Validate ISBN-13 using the standard check-digit algorithm."""
        for book in self:
            if book.isbn:
                isbn = book.isbn.replace('-', '').replace(' ', '')
                if not self._validate_isbn13(isbn):
                    raise ValidationError(
                        _('Invalid ISBN-13: "%s". '
                          'Please enter a valid 13-digit ISBN.') % book.isbn
                    )

    @api.constrains('copies_total')
    def _check_copies_total(self):
        """Ensure total copies is at least 1 for non-lost books."""
        for book in self:
            if book.copies_total < 1 and book.state != 'lost':
                raise ValidationError(
                    _('Total copies must be at least 1.')
                )

    @api.constrains('year_published')
    def _check_year_published(self):
        """Validate year_published is sensible."""
        for book in self:
            if book.year_published and (
                book.year_published < 1000 or book.year_published > 2100
            ):
                raise ValidationError(
                    _('Year Published must be between 1000 and 2100.')
                )

    # ── Computed Field Methods ────────────────────────────────────────────────
    @api.depends('borrow_ids', 'borrow_ids.state', 'copies_total')
    def _compute_copies_available(self):
        """
        Calculate available copies = total - active borrows.
        Also sets is_available flag.
        """
        for book in self:
            active_borrows = len(
                book.borrow_ids.filtered(
                    lambda b: b.state in ('borrowed', 'overdue')
                )
            )
            book.copies_available = max(0, book.copies_total - active_borrows)
            book.is_available = book.copies_available > 0

    @api.depends('copies_available', 'copies_total')
    def _compute_state(self):
        """
        Derive book state from copies_available.
        - 0 available & reservations exist → reserved
        - 0 available & no reservations   → borrowed
        - >0 available                    → available
        """
        for book in self:
            if book.copies_available > 0:
                book.state = 'available'
            elif book.reservation_ids.filtered(
                lambda r: r.state in ('pending', 'confirmed')
            ):
                book.state = 'reserved'
            else:
                book.state = 'borrowed'

    @api.depends('borrow_ids', 'borrow_ids.state')
    def _compute_borrow_count(self):
        """Count total and active borrows."""
        for book in self:
            book.borrow_count = len(book.borrow_ids)
            book.active_borrow_count = len(
                book.borrow_ids.filtered(
                    lambda b: b.state in ('borrowed', 'overdue')
                )
            )

    @api.depends('reservation_ids', 'reservation_ids.state')
    def _compute_reservation_count(self):
        """Count active reservations."""
        for book in self:
            book.reservation_count = len(
                book.reservation_ids.filtered(
                    lambda r: r.state in ('pending', 'confirmed')
                )
            )

    # ── Helper Methods ────────────────────────────────────────────────────────
    @staticmethod
    def _validate_isbn13(isbn: str) -> bool:
        """
        Validate an ISBN-13 string using the standard check-digit algorithm.
        The check digit is the last digit; computed as:
          sum(digit * (1 if i%2==0 else 3) for i, digit in enumerate(isbn[:12]))
          check = (10 - total % 10) % 10
        Returns True if valid.
        """
        if not isbn or len(isbn) != 13 or not isbn.isdigit():
            return False
        total = sum(
            int(d) * (1 if i % 2 == 0 else 3)
            for i, d in enumerate(isbn[:12])
        )
        check = (10 - total % 10) % 10
        return check == int(isbn[-1])

    def action_borrow(self):
        """Open the Borrow Wizard for this book."""
        self.ensure_one()
        if not self.is_available:
            raise UserError(
                _('No copies of "%s" are currently available for borrowing.') % self.name
            )
        return {
            'type': 'ir.actions.act_window',
            'name': _('Borrow Book'),
            'res_model': 'library.borrow.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_book_id': self.id},
        }

    def action_reserve(self):
        """Open reservation form for this book."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reserve Book'),
            'res_model': 'library.reservation',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_book_id': self.id},
        }

    # ── Smart Button Actions ──────────────────────────────────────────────────
    def action_view_borrows(self):
        """Smart button: open all borrow records for this book."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Borrow Records'),
            'res_model': 'library.borrow',
            'view_mode': 'list,form',
            'domain': [('book_id', '=', self.id)],
            'context': {'default_book_id': self.id},
        }

    def action_view_reservations(self):
        """Smart button: open reservations for this book."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reservations'),
            'res_model': 'library.reservation',
            'view_mode': 'list,form',
            'domain': [('book_id', '=', self.id)],
            'context': {'default_book_id': self.id},
        }
