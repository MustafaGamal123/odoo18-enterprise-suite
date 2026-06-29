# -*- coding: utf-8 -*-
# models/library_publisher.py
# Defines the library.publisher model representing book publishers.

from odoo import api, fields, models, _


class LibraryPublisher(models.Model):
    """
    Library Publisher model.
    Stores publisher contact details and links to published books.
    """
    _name = 'library.publisher'
    _description = 'Library Publisher'
    _order = 'name'

    # ── Contact Information ───────────────────────────────────────────────────
    name = fields.Char(
        string='Publisher Name',
        required=True,
        index=True,
        help='Official name of the publisher.',
    )
    email = fields.Char(
        string='Email',
        help='Publisher\'s contact email address.',
    )
    phone = fields.Char(
        string='Phone',
        help='Publisher\'s contact phone number.',
    )
    website = fields.Char(
        string='Website',
        help='Publisher\'s official website URL.',
    )
    address = fields.Text(
        string='Address',
        help='Publisher\'s physical mailing address.',
    )
    country_id = fields.Many2one(
        comodel_name='res.country',
        string='Country',
        help='Country where the publisher is based.',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
    )
    notes = fields.Text(
        string='Notes',
        help='Additional notes about this publisher.',
    )

    # ── Relational ────────────────────────────────────────────────────────────
    book_ids = fields.One2many(
        comodel_name='library.book',
        inverse_name='publisher_id',
        string='Published Books',
        help='Books published by this publisher.',
    )
    book_count = fields.Integer(
        string='Published Books',
        compute='_compute_book_count',
        store=True,
    )

    # ── Computed ──────────────────────────────────────────────────────────────
    @api.depends('book_ids')
    def _compute_book_count(self):
        """Count books published by this publisher."""
        for pub in self:
            pub.book_count = len(pub.book_ids)

    # ── Action Methods ────────────────────────────────────────────────────────
    def action_view_publisher_books(self):
        """Smart button — navigate to this publisher's books."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Books by %s') % self.name,
            'res_model': 'library.book',
            'view_mode': 'list,form,kanban',
            'domain': [('publisher_id', '=', self.id)],
        }

    # ── SQL Constraints ───────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)',
         'A publisher with this name already exists.'),
    ]
