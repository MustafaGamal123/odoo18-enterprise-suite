# -*- coding: utf-8 -*-
{
    'name': 'Hospital Management System',
    'version': '18.0.1.0.0',
    'category': 'Healthcare',
    'description': """
        Hospital Management System
        ==========================
        A complete enterprise-grade hospital management solution built on Odoo 18.

        Features:
        ---------
        * Patient Registration & Management
        * Doctor Scheduling & Availability
        * Department Management
        * Appointment Booking with Status Workflow
        * Prescription & Medicine Management
        * Room & Admission Management
        * PDF Reports (Patient Card, Appointment, Prescription)
        * Dashboard with Kanban, Calendar, Graph & Pivot views
        * Email Notifications & Scheduled Cron Jobs
        * Security Groups & Access Rights
        * Demo Data included
    """,
    'author': 'Hospital Management Team',
    'website': 'https://github.com/yourusername/odoo18-hospital-management',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',
        'product',
        'account',
        'calendar',
        'web',
    ],
    'data': [
        # Security (must be first)
        'security/hospital_security.xml',
        'security/ir.model.access.csv',
        # Data
        'data/hospital_sequences.xml',
        'data/mail_templates.xml',
        'data/hospital_cron.xml',
        # Views
        'views/hospital_views.xml',
        'views/department_views.xml',
        'views/medicine_views.xml',
        'views/room_views.xml',
        'views/patient_views.xml',
        'views/doctor_views.xml',
        'views/appointment_views.xml',
        'views/prescription_views.xml',
        'views/admission_views.xml',
        'views/menu_views.xml',
        # Wizard
        'wizard/appointment_wizard_views.xml',
        # Reports
        'report/patient_card_report.xml',
        'report/appointment_report.xml',
        'report/prescription_report.xml',
    ],
    'demo': [
        'data/demo_data.xml',
    ],
    'assets': {
        'web.assets_backend': [],
    },
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 1,
}
