{
    'name': 'Real Estate Management',
    'version': '18.0.0.1.3',
    'category': 'Productivity',
    'summary': 'A simple custom module for managing basic business data',
    'icon': '/real_estate_management/static/description/gift.png',
    'depends': [
        'base',
        'mail',
        'account',
        'sale_management',
        'pos_restaurant',
        'contacts'
    ],
    'author': 'Mostafa Gamal',
    'website': 'https://google.com',

    'license': 'LGPL-3',

    'data': [
        # ── 1. Security groups MUST come first (referenced by record rules & CSV) ──
        'security/security_groups.xml',
        # ── 2. Model-level access rights (CRUD per group) ──
        'security/ir.model.access.csv',
        # ── 3. Record rules (row-level visibility filters) ──
        'security/record_rules.xml',
        # ── 4. Seed data ──
        'data/property_product.xml',
        # ── 5. Views ──
        'views/base_menu.xml',
        'views/client_action.xml',
        'views/owner.xml',
        'views/property.xml',
        'views/sale_integration.xml',
        'views/res_partner_view.xml',
        'views/building_view.xml',
        # ── 6. Wizards ──
        'wizards/property_state_wizard_view.xml',
        # ── 7. Reports ──
        'reports/property_report.xml',
    ],

    'tests': [
        'tests/test_property.py',
    ],


    'assets': {
        'web.assets_backend': [
            'real_estate_management/static/src/css/property.css',
            # OWL Client Action assets (order: XML template → JS → CSS)
            'real_estate_management/static/src/components/listView/listView.xml',
            'real_estate_management/static/src/components/listView/listView.js',
            'real_estate_management/static/src/components/listView/listView.css',
        ],
    },

    'application': True,
}
