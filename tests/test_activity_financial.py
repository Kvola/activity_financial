# -*- coding: utf-8 -*-

from odoo.tests import TransactionCase, tagged
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from unittest.mock import patch, MagicMock
import base64
import json


@tagged('post_install', '-at_install')
class TestActivityFinancial(TransactionCase):
    
    def setUp(self):
        super().setUp()
        
        # Créer des données de test
        self.user = self.env['res.users'].create({
            'name': 'Test User',
            'login': 'testuser',
            'email': 'test@example.com',
        })
        
        # Créer une devise de test
        self.currency = self.env.ref('base.EUR')
        
        # Créer une société de test
        self.company = self.env['res.company'].create({
            'name': 'Test Company',
            'currency_id': self.currency.id,
        })
        
        # Créer des catégories pour les tests
        self.expense_category = self.env['activity.expense.category'].create({
            'name': 'Marketing',
            'code': 'MKT'
        }) if 'activity.expense.category' in self.env else None
        
        self.budget_category = self.env['activity.budget.category'].create({
            'name': 'Operational',
            'code': 'OPE'
        }) if 'activity.budget.category' in self.env else None
        
        # Activité principale pour les tests
        self.activity = self.env['activity.financial'].create({
            'name': 'Test Activity',
            'start_date': datetime.now().date(),
            'end_date': datetime.now().date() + timedelta(days=30),
            'responsible_id': self.user.id,
            'company_id': self.company.id,
        })
    
    def test_activity_creation(self):
        """Test la création d'une activité"""
        activity = self.env['activity.financial'].create({
            'name': 'New Activity',
            'start_date': datetime.now().date(),
            'responsible_id': self.user.id,
        })
        
        self.assertTrue(activity.id)
        self.assertEqual(activity.name, 'New Activity')
        self.assertEqual(activity.state, 'draft')
        self.assertNotEqual(activity.code, 'New')
        self.assertEqual(activity.responsible_id, self.user)
    
    def test_display_name_computation(self):
        """Test le calcul du nom d'affichage"""
        # Test avec un code généré
        self.assertIn(self.activity.name, self.activity.display_name)
        self.assertIn(self.activity.code, self.activity.display_name)
        
        # Test sans code
        activity_no_code = self.activity.copy({'code': False})
        self.assertEqual(activity_no_code.display_name, activity_no_code.name)
    
    def test_date_validation(self):
        """Test la validation des dates"""
        with self.assertRaises(ValidationError):
            self.env['activity.financial'].create({
                'name': 'Invalid Dates Activity',
                'start_date': datetime.now().date() + timedelta(days=10),
                'end_date': datetime.now().date(),
                'responsible_id': self.user.id,
            })
    
    def test_state_transitions(self):
        """Test les transitions d'état"""
        # Test confirm
        self.activity.action_confirm()
        self.assertEqual(self.activity.state, 'confirmed')
        
        # Test start
        self.activity.action_start()
        self.assertEqual(self.activity.state, 'active')
        
        # Test close
        self.activity.action_close()
        self.assertEqual(self.activity.state, 'closed')
        
        # Test reset to draft
        self.activity.action_reset_to_draft()
        self.assertEqual(self.activity.state, 'draft')
    
    def test_invalid_state_transitions(self):
        """Test les transitions d'état invalides"""
        # Essayer de démarrer une activité en brouillon
        with self.assertRaises(UserError):
            self.activity.action_start()
        
        # Essayer d'annuler une activité fermée
        self.activity.write({'state': 'closed'})
        with self.assertRaises(UserError):
            self.activity.action_cancel()
    
    def test_financial_computations(self):
        """Test les calculs financiers"""
        # Créer des revenus
        revenue1 = self.env['activity.revenue'].create({
            'name': 'Revenue 1',
            'amount': 1000,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
        })
        
        revenue2 = self.env['activity.revenue'].create({
            'name': 'Revenue 2',
            'amount': 500,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
        })
        
        # Créer des dépenses
        expense_data = {
            'name': 'Expense 1',
            'amount': 300,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
            'state': 'approved',
        }
        
        if self.expense_category:
            expense_data['category_id'] = self.expense_category.id
        
        expense1 = self.env['activity.expense'].create(expense_data)
        
        expense2_data = {
            'name': 'Expense 2',
            'amount': 200,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
            'state': 'approved',
        }
        
        if self.expense_category:
            expense2_data['category_id'] = self.expense_category.id
            
        expense2 = self.env['activity.expense'].create(expense2_data)
        
        # Forcer le recalcul
        self.activity._compute_financials()
        
        # Vérifier les calculs
        self.assertEqual(self.activity.total_revenue, 1500)
        self.assertEqual(self.activity.total_expense, 500)
        self.assertEqual(self.activity.net_result, 1000)
    
    def test_budget_computations(self):
        """Test les calculs budgétaires"""
        # Créer des budgets
        budget_data = {
            'amount': 2000,
            'activity_id': self.activity.id,
            'spent_amount': 800,
        }
        
        if self.budget_category:
            budget_data.update({
                'category_id': self.budget_category.id,
                'name': 'Test Budget'
            })
        
        budget = self.env['activity.budget'].create(budget_data)
        
        # Créer une dépense pour tester le calcul
        expense_data = {
            'name': 'Budget Expense',
            'amount': 800,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
            'state': 'approved',
        }
        
        if self.expense_category:
            expense_data['category_id'] = self.expense_category.id
            
        expense = self.env['activity.expense'].create(expense_data)
        
        # Forcer le recalcul
        self.activity._compute_budget()
        
        # Vérifier les calculs
        self.assertEqual(self.activity.total_budget, 2000)
        self.assertEqual(self.activity.budget_variance, 1200)  # 2000 - 800
        self.assertEqual(self.activity.budget_usage_percent, 40.0)  # 800/2000 * 100
    
    def test_counts_computation(self):
        """Test le calcul des compteurs"""
        # Créer des éléments
        self.env['activity.revenue'].create({
            'name': 'Revenue Count Test',
            'amount': 100,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
        })
        
        expense_data = {
            'name': 'Expense Count Test',
            'amount': 50,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
            'state': 'draft',
        }
        
        if self.expense_category:
            expense_data['category_id'] = self.expense_category.id
            
        self.env['activity.expense'].create(expense_data)
        
        budget_data = {
            'amount': 200,
            'activity_id': self.activity.id,
        }
        
        if self.budget_category:
            budget_data.update({
                'category_id': self.budget_category.id,
                'name': 'Count Test Budget'
            })
            
        self.env['activity.budget'].create(budget_data)
        
        # Forcer le recalcul
        self.activity._compute_counts()
        
        # Vérifier les compteurs
        self.assertEqual(self.activity.revenue_count, 1)
        self.assertEqual(self.activity.expense_count, 1)
        self.assertEqual(self.activity.budget_count, 1)
    
    def test_view_actions(self):
        """Test les actions d'ouverture des vues"""
        # Test view revenues
        action = self.activity.action_view_revenues()
        self.assertIsInstance(action, dict)
        self.assertIn('domain', action)
        self.assertIn('context', action)
        
        # Test view expenses
        action = self.activity.action_view_expenses()
        self.assertIsInstance(action, dict)
        self.assertIn('domain', action)
        self.assertIn('context', action)
        
        # Test view budgets
        action = self.activity.action_view_budgets()
        self.assertIsInstance(action, dict)
        self.assertIn('domain', action)
        self.assertIn('context', action)
    
    def test_get_dashboard_data_basic(self):
        """Test basique des données de dashboard"""
        data = self.activity.get_dashboard_data('current_year')
        
        # Vérifier la structure des données
        self.assertIn('kpis', data)
        self.assertIn('charts', data)
        self.assertIn('alerts', data)
        self.assertIn('currency_symbol', data)
        
        # Vérifier les KPIs
        kpis = data['kpis']
        self.assertIn('total_activities', kpis)
        self.assertIn('active_activities', kpis)
        self.assertIn('total_revenue', kpis)
        self.assertIn('total_expense', kpis)
        self.assertIn('net_result', kpis)
        self.assertIn('budget_usage', kpis)
        
        # Vérifier les graphiques
        charts = data['charts']
        expected_charts = ['revenue_trend', 'expense_by_category', 'budget_analysis', 
                          'top_activities', 'monthly_comparison']
        for chart in expected_charts:
            self.assertIn(chart, charts)
    
    def test_dashboard_data_with_real_data(self):
        """Test des données de dashboard avec données réelles"""
        # Créer des données de test
        self.env['activity.revenue'].create({
            'name': 'Dashboard Revenue',
            'amount': 1000,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
        })
        
        expense_data = {
            'name': 'Dashboard Expense',
            'amount': 400,
            'activity_id': self.activity.id,
            'date': datetime.now().date(),
            'state': 'approved',
        }
        
        if self.expense_category:
            expense_data['category_id'] = self.expense_category.id
            
        self.env['activity.expense'].create(expense_data)
        
        data = self.activity.get_dashboard_data('current_year')
        
        # Vérifier que les données sont reflétées
        self.assertGreater(data['kpis']['total_revenue'], 0)
        self.assertGreater(data['kpis']['total_expense'], 0)
        self.assertEqual(data['kpis']['net_result'], 600)  # 1000 - 400
    
    def test_get_activities_for_period(self):
        """Test la récupération d'activités par période"""
        # Test période courante
        activities = self.activity._get_activities_for_period('current_year')
        self.assertIn(self.activity, activities)
        
        # Test période mois courant
        activities = self.activity._get_activities_for_period('current_month')
        self.assertIn(self.activity, activities)
        
        # Test toutes les données
        activities = self.activity._get_activities_for_period('all')
        self.assertIn(self.activity, activities)
    
    def test_export_preview_generation(self):
        """Test la génération d'aperçu d'export"""
        preview = self.activity.generate_export_preview('pdf', 'current_year')
        
        self.assertIsInstance(preview, dict)
        self.assertIn('format', preview)
        self.assertIn('period', preview)
        self.assertIn('activities_count', preview)
        self.assertIn('estimated_size', preview)
        self.assertEqual(preview['format'], 'PDF')
    
    def test_export_formats_availability(self):
        """Test la disponibilité des formats d'export"""
        formats = self.activity.get_export_formats()
        
        self.assertIsInstance(formats, list)
        self.assertGreater(len(formats), 0)
        
        # Vérifier qu'au moins JSON est disponible
        json_format = next((f for f in formats if f['key'] == 'json'), None)
        self.assertIsNotNone(json_format)
        self.assertTrue(json_format['available'])
    
    def test_check_export_dependencies(self):
        """Test la vérification des dépendances d'export"""
        deps = self.activity.check_export_dependencies()
        
        self.assertIsInstance(deps, dict)
        self.assertIn('available', deps)
        self.assertIn('missing', deps)
        self.assertIn('message', deps)
    
    @patch('odoo.addons.activity_financial.models.activity.REPORTLAB_AVAILABLE', True)
    def test_export_dashboard_json(self):
        """Test l'export JSON"""
        with patch('tempfile.NamedTemporaryFile'), \
             patch('builtins.open'), \
             patch('os.unlink'):
            
            result = self.activity.export_dashboard_json('current_year')
            
            self.assertIsInstance(result, dict)
            self.assertEqual(result['type'], 'ir.actions.act_url')
            self.assertIn('url', result)
    
    def test_dashboard_backup_generation(self):
        """Test la génération de sauvegarde"""
        backup = self.activity._generate_dashboard_backup('current_year')
        
        self.assertIsInstance(backup, dict)
        self.assertIn('export_info', backup)
        self.assertIn('dashboard_summary', backup)
        self.assertIn('activities_detail', backup)
        
        # Vérifier les infos d'export
        export_info = backup['export_info']
        self.assertEqual(export_info['period'], 'current_year')
        self.assertIn('export_date', export_info)
        self.assertIn('user', export_info)
        self.assertIn('company', export_info)
    
    def test_validate_export_data(self):
        """Test la validation des données d'export"""
        # Données valides
        valid_data = {
            'kpis': {
                'total_activities': 1,
                'active_activities': 1,
                'total_revenue': 1000,
                'total_expense': 500,
                'net_result': 500,
                'budget_usage': 50
            },
            'charts': {},
            'alerts': [],
            'currency_symbol': 'CFA'
        }
        
        # Ne doit pas lever d'exception
        self.activity._validate_export_data(valid_data)
        
        # Données invalides
        invalid_data = {'kpis': {}}
        
        with self.assertRaises(ValidationError):
            self.activity._validate_export_data(invalid_data)
    
    def test_estimate_export_size(self):
        """Test l'estimation de taille d'export"""
        data = {'charts': {}}
        
        size = self.activity._estimate_export_size('pdf', data, 5)
        self.assertIsInstance(size, str)
        self.assertTrue(size.endswith('KB') or size.endswith('MB'))
        
        size = self.activity._estimate_export_size('excel', data, 10)
        self.assertIsInstance(size, str)
        
        size = self.activity._estimate_export_size('json', data, 1)
        self.assertIsInstance(size, str)
    
    def test_dashboard_alerts_generation(self):
        """Test la génération d'alertes"""
        activities = self.env['activity.financial'].browse([self.activity.id])
        alerts = self.activity._get_dashboard_alerts(activities)
        
        self.assertIsInstance(alerts, list)
        
        # Chaque alerte doit avoir la bonne structure
        for alert in alerts:
            self.assertIn('type', alert)
            self.assertIn('title', alert)
            self.assertIn('message', alert)
            self.assertIn(alert['type'], ['danger', 'warning', 'info', 'success'])
    
    def test_kpis_computation_error_handling(self):
        """Test la gestion d'erreurs dans le calcul des KPIs"""
        # Test avec des activités vides
        empty_activities = self.env['activity.financial'].browse()
        kpis = self.activity._compute_dashboard_kpis(empty_activities)
        
        self.assertEqual(kpis['total_activities'], 0)
        self.assertEqual(kpis['total_revenue'], 0)
        self.assertEqual(kpis['total_expense'], 0)
        self.assertEqual(kpis['budget_usage'], 0)
    
    def test_chart_data_preparation(self):
        """Test la préparation des données de graphiques"""
        activities = self.env['activity.financial'].browse([self.activity.id])
        charts = self.activity._prepare_dashboard_charts(activities)
        
        # Vérifier que tous les graphiques sont présents
        expected_charts = ['revenue_trend', 'expense_by_category', 'budget_analysis', 
                          'top_activities', 'monthly_comparison']
        
        for chart_name in expected_charts:
            self.assertIn(chart_name, charts)
            chart = charts[chart_name]
            self.assertIn('type', chart)
            self.assertIn('labels', chart)
            self.assertIn('datasets', chart)
    
    def test_revenue_trend_data(self):
        """Test spécifique pour les données de tendance des revenus"""
        # Créer des revenus avec des dates différentes
        revenue1 = self.env['activity.revenue'].create({
            'name': 'Revenue Jan',
            'amount': 1000,
            'activity_id': self.activity.id,
            'date': datetime(2024, 1, 15).date(),
        })
        
        revenue2 = self.env['activity.revenue'].create({
            'name': 'Revenue Feb',
            'amount': 1500,
            'activity_id': self.activity.id,
            'date': datetime(2024, 2, 15).date(),
        })
        
        activities = self.env['activity.financial'].browse([self.activity.id])
        trend_data = self.activity._get_revenue_trend_data(
            activities, 
            datetime(2024, 1, 1).date(), 
            datetime(2024, 12, 31).date()
        )
        
        self.assertEqual(trend_data['type'], 'line')
        self.assertGreater(len(trend_data['labels']), 0)
        self.assertGreater(len(trend_data['datasets']), 0)
        self.assertEqual(len(trend_data['datasets'][0]['data']), len(trend_data['labels']))
    
    def test_export_methods_without_libraries(self):
        """Test les méthodes d'export sans les bibliothèques"""
        # Test JSON (toujours disponible)
        with patch('json.dumps') as mock_dumps:
            mock_dumps.return_value = '{"test": "data"}'
            result = self.activity.export_dashboard_json('current_year')
            self.assertIsInstance(result, dict)
    
    def test_dashboard_error_handling(self):
        """Test la gestion d'erreurs dans le dashboard"""
        # Simuler une erreur dans get_dashboard_data
        with patch.object(self.activity, '_compute_dashboard_kpis', side_effect=Exception("Test error")):
            data = self.activity.get_dashboard_data('current_year')
            
            # Devrait retourner des données par défaut
            self.assertIn('error', data)
            self.assertEqual(data['kpis']['total_activities'], 0)
    
    def test_currency_handling(self):
        """Test la gestion des devises"""
        # Test avec devise de l'entreprise
        data = self.activity.get_dashboard_data('current_year')
        self.assertEqual(data['currency_symbol'], self.currency.symbol)
        
        # Test sans devise définie
        self.activity.company_id.currency_id = False
        data = self.activity.get_dashboard_data('current_year')
        self.assertEqual(data['currency_symbol'], 'CFA')  # Valeur par défaut
    
    def test_period_filtering(self):
        """Test le filtrage par période"""
        # Créer une activité dans le passé
        old_activity = self.env['activity.financial'].create({
            'name': 'Old Activity',
            'start_date': datetime(2020, 1, 1).date(),
            'end_date': datetime(2020, 12, 31).date(),
            'responsible_id': self.user.id,
        })
        
        # Test période année courante
        current_activities = self.activity._get_activities_for_period('current_year')
        self.assertIn(self.activity, current_activities)
        
        # L'ancienne activité ne devrait pas être incluse
        # (sauf si nous sommes en 2020, mais c'est peu probable)
        if datetime.now().year != 2020:
            self.assertNotIn(old_activity, current_activities)
    
    def tearDown(self):
        """Nettoyage après les tests"""
        super().tearDown()
        
        # Nettoyer les données de test si nécessaire
        # (Odoo nettoie automatiquement avec TransactionCase)
        pass


class TestActivityFinancialIntegration(TransactionCase):
    """Tests d'intégration pour vérifier les interactions entre modules"""
    
    def setUp(self):
        super().setUp()
        
        self.activity = self.env['activity.financial'].create({
            'name': 'Integration Test Activity',
            'start_date': datetime.now().date(),
            'responsible_id': self.env.user.id,
        })
    
    def test_mail_integration(self):
        """Test l'intégration avec le système de messagerie"""
        # Vérifier que l'activité hérite bien de mail.thread
        self.assertTrue(hasattr(self.activity, 'message_post'))
        self.assertTrue(hasattr(self.activity, 'message_ids'))
        
        # Test d'envoi de message
        self.activity.message_post(body="Test message")
        self.assertGreater(len(self.activity.message_ids), 0)
    
    def test_sequence_integration(self):
        """Test l'intégration avec les séquences"""
        # Créer une nouvelle activité
        activity = self.env['activity.financial'].create({
            'name': 'Sequence Test',
            'start_date': datetime.now().date(),
            'responsible_id': self.env.user.id,
        })
        
        # Vérifier que le code a été généré
        self.assertNotEqual(activity.code, 'New')
        self.assertTrue(len(activity.code) > 0)
    
    def test_company_integration(self):
        """Test l'intégration avec les sociétés"""
        # Vérifier que la société par défaut est définie
        self.assertTrue(self.activity.company_id)
        self.assertEqual(self.activity.company_id, self.env.company)
        
        # Test avec une société différente
        new_company = self.env['res.company'].create({
            'name': 'Test Company 2',
        })
        
        activity = self.env['activity.financial'].create({
            'name': 'Company Test',
            'start_date': datetime.now().date(),
            'responsible_id': self.env.user.id,
            'company_id': new_company.id,
        })
        
        self.assertEqual(activity.company_id, new_company)