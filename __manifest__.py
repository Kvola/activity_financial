{
    'name': 'Gestion Financière d\'Activités',
    'version': '17.0.1.0.0',
    'category': 'Accounting/Financial Management',
    'summary': 'Gestion complète des revenus, dépenses et budgets d\'activités avec tableau de bord OWL',
    'description': """
        Module de gestion financière d'activités pour Odoo 17:
        - Enregistrement des revenus et dépenses
        - Analyse budgétaire avancée
        - Tableau de bord interactif avec OWL
        - Graphiques exportables en PDF
        - Rapports financiers détaillés
    """,
    'author': 'DIBI Bi Kavola Augustin',
    'website': 'https://www.dibi.ci',
    'depends': ['base', 'account', 'web', 'mail', 'website', 'portal','website_payment'],
    'data': [
        'security/security.xml',
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'data/activity_sequence.xml',
        'views/activity_views.xml',
        'views/revenue_views.xml',
        'views/expense_views.xml',
        'views/budget_views.xml',
        'views/dashboard_views.xml',
        'reports/activity_report_templates.xml',
        'reports/activity_reports.xml',
        'wizard/budget_analysis_wizard_views.xml',
        'views/activity_financial_demo_views.xml',
        'wizard/expense_reject_wizard_views.xml',
       # 'data/website_menu.xml',
        'views/expense_template.xml',
        'wizard/expense_reject_wizard_views.xml',
        #'data/budget_analysis_data.xml',
        #'reports/budget_analysis_reports.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'activity_financial/static/src/scss/dashboard.scss',
            'activity_financial/static/src/css/dashboard.css',
            'activity_financial/static/src/js/dashboard/**/*.js',
            'activity_financial/static/src/xml/dashboard.xml',
        ],
         'web.assets_frontend': [
             'activity_financial/static/src/css/expense_website.css',
             'activity_financial/static/src/js/expense/expense_website.js',
         ],
    },
    'demo': [
        'data/demo_data.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
    'license': 'LGPL-3',
    'pre_init_hook': 'pre_init_check',
    'post_init_hook': 'post_init_setup',
}