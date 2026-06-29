# -*- coding: utf-8 -*-
# models/library_category.py
# Defines the library.category model representing book genres / classifications.
# Supports hierarchical categories (parent/child) for multi-level classification.

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class LibraryCategory(models.Model):
    """
    Book Category / Genre model.
    Supports a recursive parent-child hierarchy (e.g., Science > Physics > Quantum Mechanics).
    """
    _name = 'library.category'
    _description = 'Library Book Category'
    _order = 'name'
    # _parent_store enables fast hierarchical queries using parent_path
    _parent_store = True
    _rec_name = 'complete_name'

    # ── Basic fields ──────────────────────────────────────────────────────────
    name = fields.Char(
        string='Category Name',
        required=True,
        index=True,
        help='Name of the category or genre.',
    )
    complete_name = fields.Char(
        string='Full Category Path',
        compute='_compute_complete_name',
        recursive=True,
        store=True,
        help='Full hierarchical path, e.g. Science / Physics.',
    )
    description = fields.Text(
        string='Description',
        help='Short description or notes about this category.',
    )
    color = fields.Integer(
        string='Color Index',
        default=0,
        help='Color used in Kanban view.',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Uncheck to archive this category.',
    )

    # ── Hierarchy fields ──────────────────────────────────────────────────────
    parent_id = fields.Many2one(
        comodel_name='library.category',
        string='Parent Category',
        index=True,
        ondelete='restrict',
        help='Parent category for hierarchical classification.',
    )
    parent_path = fields.Char(index=True, unaccent=False)
    child_ids = fields.One2many(
        comodel_name='library.category',
        inverse_name='parent_id',
        string='Sub-categories',
    )

    # ── Relational ────────────────────────────────────────────────────────────
    book_ids = fields.Many2many(
        comodel_name='library.book',
        relation='library_book_category_rel',
        column1='category_id',
        column2='book_id',
        string='Books',
    )
    book_count = fields.Integer(
        string='Book Count',
        compute='_compute_book_count',
        store=True,
        help='Number of books in this category (not recursive).',
    )

    # ── Constraints ───────────────────────────────────────────────────────────
    _sql_constraints = [
        ('name_parent_unique', 'UNIQUE(name, parent_id)',
         'A category with this name already exists under the same parent.'),
    ]

    @api.constrains('parent_id')
    def _check_category_recursion(self):
        """Prevent circular parent references."""
        if not self._check_recursion():
            raise ValidationError(_('You cannot create recursive categories.'))

    # ── Computed fields ───────────────────────────────────────────────────────
    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        """Build the full path: Parent / Child / Grandchild."""
        for cat in self:
            if cat.parent_id:
                cat.complete_name = f'{cat.parent_id.complete_name} / {cat.name}'
            else:
                cat.complete_name = cat.name

    @api.depends('book_ids')
    def _compute_book_count(self):
        """Count books belonging to this category."""
        for cat in self:
            cat.book_count = len(cat.book_ids)

    # ── Action Methods ────────────────────────────────────────────────────────
    def action_view_category_books(self):
        """Smart button — navigate to books in this category."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Books in %s') % self.name,
            'res_model': 'library.book',
            'view_mode': 'list,form,kanban',
            'domain': [('category_ids', 'in', [self.id])],
        }

    # ── Name-get override ─────────────────────────────────────────────────────
    def name_get(self):
        """Return complete_name in dropdowns for better UX."""
        return [(cat.id, cat.complete_name) for cat in self]
