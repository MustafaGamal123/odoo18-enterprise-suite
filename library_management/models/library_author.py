# -*- coding: utf-8 -*-
# models/library_author.py
# Defines the library.author model representing book authors.
# Linked to books via Many2many so a book can have multiple authors.

from odoo import api, fields, models, _


class LibraryAuthor(models.Model):
    """
    Library Author model.
    Stores author biographical information and links to authored books.
    """
    _name = 'library.author'
    _description = 'Library Author'
    _order = 'name'
    _rec_name = 'name'

    # ── Personal Information ──────────────────────────────────────────────────
    name = fields.Char(
        string='Author Name',
        required=True,
        index=True,
        help='Full name of the author.',
    )
    photo = fields.Image(
        string='Author Photo',
        max_width=256,
        max_height=256,
        help='Portrait photo of the author.',
    )
    bio = fields.Text(
        string='Biography',
        help='Short biography or description of the author.',
    )
    birth_date = fields.Date(
        string='Date of Birth',
        help='Author\'s birth date.',
    )
    death_date = fields.Date(
        string='Date of Death',
        help='Author\'s death date (if applicable).',
    )
    nationality = fields.Char(
        string='Nationality',
        help='Country of origin or citizenship.',
    )
    website = fields.Char(
        string='Website',
        help='Official author website or social media URL.',
    )
    email = fields.Char(
        string='Email',
        help='Contact email for the author.',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Uncheck to archive this author.',
    )

    # ── Relational ────────────────────────────────────────────────────────────
    book_ids = fields.Many2many(
        comodel_name='library.book',
        relation='library_book_author_rel',
        column1='author_id',
        column2='book_id',
        string='Books',
        help='Books written by this author.',
    )
    book_count = fields.Integer(
        string='Books Written',
        compute='_compute_book_count',
        store=True,
        help='Total number of books by this author in the library.',
    )

    # ── Computed ──────────────────────────────────────────────────────────────
    @api.depends('book_ids')
    def _compute_book_count(self):
        """Count books associated with this author."""
        for author in self:
            author.book_count = len(author.book_ids)

    # ── Action Methods ────────────────────────────────────────────────────────
    def action_view_author_books(self):
        """Smart button — navigate to this author's books."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Books by %s') % self.name,
            'res_model': 'library.book',
            'view_mode': 'list,form,kanban',
            'domain': [('author_ids', 'in', [self.id])],
        }

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)',
         'An author with this name already exists.'),
    ]
