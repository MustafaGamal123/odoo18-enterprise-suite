# -*- coding: utf-8 -*-
# Library Management System — __manifest__.py
# Defines module metadata, dependencies, data files, and assets for Odoo 18.

{
    'name': 'Library Management System',
    'version': '18.0.1.0.0',
    'category': 'Services/Library',
    'summary': 'Complete Library Management: Books, Members, Borrowing, Reservations & Fines',
    'description': """
        Library Management System
        =========================
        A complete enterprise-grade library management solution built on Odoo 18.

        Features:
        ---------
        * Book Catalogue with ISBN-13 Validation & Barcode Support
        * Author, Publisher & Category Management
        * Library Member Registration & Membership Tracking
        * Borrow & Return Workflow with Overdue Detection
        * Automatic Fine Calculation (daily rate)
        * Reservation Queue with Priority Management
        * Maximum Borrow Limit per Member
        * Multi-Copy Book Support
        * Email Notifications (borrow, return, overdue, fine)
        * Cron Jobs (overdue detection, membership expiry)
        * QWeb PDF Reports: Borrow Receipt, Library Card, Fine Report
        * Dashboard with Kanban, Graph, Pivot & Calendar Views
        * Security Groups: User, Librarian, Manager
        * Demo Data included
    """,
    'author': 'Library Management Team',
    'website': 'https://github.com/yourusername/odoo18-library-management',
    'license': 'LGPL-3',

    # ── Dependencies ──────────────────────────────────────────────────────────
    'depends': [
        'base',      # Core Odoo framework
        'mail',      # Email & chatter support
        'web',       # Web client assets
    ],

    # ── Data Files (loaded in order) ──────────────────────────────────────────
    'data': [
        # 1. Security (always first)
        'security/library_security.xml',
        'security/ir.model.access.csv',

        # 2. Sequences & configuration data
        'data/library_sequences.xml',

        # 3. Email templates
        'data/mail_templates.xml',

        # 4. Cron jobs (scheduled actions)
        'data/library_cron.xml',

        # 5. Views — models
        'views/library_book_views.xml',
        'views/library_author_views.xml',
        'views/library_category_views.xml',
        'views/library_publisher_views.xml',
        'views/library_member_views.xml',
        'views/library_borrow_views.xml',
        'views/library_reservation_views.xml',
        'views/library_fine_views.xml',
        'views/library_dashboard_views.xml',

        # 6. Menus & actions (last view file)
        'views/library_menu_views.xml',

        # 7. Wizards
        'wizard/borrow_wizard_views.xml',
        'wizard/return_wizard_views.xml',

        # 8. Reports
        'report/borrow_receipt_report.xml',
        'report/library_card_report.xml',
        'report/fine_report.xml',
    ],

    # ── Demo Data ─────────────────────────────────────────────────────────────
    'demo': [
        'data/demo_data.xml',
    ],

    # ── Assets ────────────────────────────────────────────────────────────────
    'assets': {
        'web.assets_backend': [],
    },

    'images': ['static/description/icon.png'],
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 10,
}
