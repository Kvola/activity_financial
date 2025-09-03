from odoo import models, fields, api
from datetime import datetime, timedelta, date
import random

class ActivityFinancialDemo(models.Model):
    _name = 'activity.financial.demo'
    _description = 'Générateur de données de démonstration'

    @api.model
    def create_demo_data(self):
        """Crée un jeu de données de démonstration complet"""
        
        # 1. Créer les catégories de dépenses
        expense_categories = self._create_expense_categories()
        
        # 2. Créer les catégories de revenus
        revenue_categories = self._create_revenue_categories()
        
        # 3. Créer les partenaires (clients/fournisseurs)
        partners = self._create_partners()
        
        # 4. Créer les activités financières
        activities = self._create_activities()
        
        # 5. Créer les budgets
        budgets = self._create_budgets(activities, expense_categories)
        
        # 6. Créer les revenus
        revenues = self._create_revenues(activities, revenue_categories, partners)
        
        # 7. Créer les dépenses
        expenses = self._create_expenses(activities, expense_categories, partners)
        
        return {
            'activities_created': len(activities),
            'budgets_created': len(budgets),
            'revenues_created': len(revenues),
            'expenses_created': len(expenses),
            'categories_created': len(expense_categories) + len(revenue_categories),
            'partners_created': len(partners)
        }

    def _create_expense_categories(self):
        """Crée les catégories de dépenses"""
        categories_data = [
            {'name': 'Marketing et Communication', 'code': 'MARKET', 'sequence': 10, 'color': 1},
            {'name': 'Frais de Personnel', 'code': 'STAFF', 'sequence': 20, 'color': 2},
            {'name': 'Matériel et Équipement', 'code': 'EQUIP', 'sequence': 30, 'color': 3},
            {'name': 'Déplacements', 'code': 'TRAVEL', 'sequence': 40, 'color': 4},
            {'name': 'Prestations Externes', 'code': 'EXTERN', 'sequence': 50, 'color': 5},
            {'name': 'Fournitures Bureau', 'code': 'OFFICE', 'sequence': 60, 'color': 6},
            {'name': 'Formation', 'code': 'TRAINING', 'sequence': 70, 'color': 7},
            {'name': 'Événements', 'code': 'EVENTS', 'sequence': 80, 'color': 8},
            {'name': 'Infrastructure IT', 'code': 'IT', 'sequence': 90, 'color': 9},
            {'name': 'Autres', 'code': 'OTHER', 'sequence': 100, 'color': 10}
        ]
        
        categories = []
        for cat_data in categories_data:
            category = self.env['activity.expense.category'].create(cat_data)
            categories.append(category)
        
        return categories

    def _create_revenue_categories(self):
        """Crée les catégories de revenus"""
        categories_data = [
            {'name': 'Ventes Produits', 'code': 'SALES', 'sequence': 10, 'color': 1},
            {'name': 'Prestations Services', 'code': 'SERVICES', 'sequence': 20, 'color': 2},
            {'name': 'Subventions', 'code': 'GRANTS', 'sequence': 30, 'color': 3},
            {'name': 'Sponsoring', 'code': 'SPONSOR', 'sequence': 40, 'color': 4},
            {'name': 'Formations', 'code': 'TRAINING', 'sequence': 50, 'color': 5},
            {'name': 'Licences', 'code': 'LICENSES', 'sequence': 60, 'color': 6},
            {'name': 'Partenariats', 'code': 'PARTNER', 'sequence': 70, 'color': 7},
            {'name': 'Autres Revenus', 'code': 'OTHER', 'sequence': 80, 'color': 8}
        ]
        
        categories = []
        for cat_data in categories_data:
            category = self.env['activity.revenue.category'].create(cat_data)
            categories.append(category)
        
        return categories

    def _create_partners(self):
        """Crée des partenaires de démonstration"""
        partners_data = [
            # Clients
            {'name': 'TechnoSoft SARL', 'is_company': True, 'supplier_rank': 0, 'customer_rank': 1},
            {'name': 'Innovation Corp', 'is_company': True, 'supplier_rank': 0, 'customer_rank': 1},
            {'name': 'Digital Solutions', 'is_company': True, 'supplier_rank': 0, 'customer_rank': 1},
            {'name': 'StartUp Incubator', 'is_company': True, 'supplier_rank': 0, 'customer_rank': 1},
            {'name': 'Global Enterprises', 'is_company': True, 'supplier_rank': 0, 'customer_rank': 1},
            
            # Fournisseurs
            {'name': 'Office Supplies Co.', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'Marketing Agency Pro', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'IT Services Plus', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'Travel Express', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'Event Organizers Ltd', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'Training Institute', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0},
            {'name': 'Equipment Rental', 'is_company': True, 'supplier_rank': 1, 'customer_rank': 0}
        ]
        
        partners = []
        for partner_data in partners_data:
            partner = self.env['res.partner'].create(partner_data)
            partners.append(partner)
        
        return partners

    def _create_activities(self):
        """Crée des activités financières de démonstration"""
        current_year = date.today().year
        
        activities_data = [
            {
                'name': 'Développement Application Mobile',
                'code': 'DEV-APP-2025',
                'description': '<p>Développement d\'une application mobile innovante pour nos clients.</p>',
                'start_date': date(current_year, 1, 15),
                'end_date': date(current_year, 8, 30),
                'state': 'active',
                'color': 1
            },
            {
                'name': 'Campagne Marketing Digital',
                'code': 'CAMP-MKT-2025',
                'description': '<p>Campagne de marketing digital sur 6 mois pour promouvoir nos services.</p>',
                'start_date': date(current_year, 2, 1),
                'end_date': date(current_year, 7, 31),
                'state': 'active',
                'color': 2
            },
            {
                'name': 'Formation Équipe Commerciale',
                'code': 'FORM-SALES-2025',
                'description': '<p>Programme de formation pour améliorer les compétences de l\'équipe commerciale.</p>',
                'start_date': date(current_year, 3, 1),
                'end_date': date(current_year, 5, 31),
                'state': 'closed',
                'color': 3
            },
            {
                'name': 'Salon Professionnel Tech 2025',
                'code': 'SALON-TECH-2025',
                'description': '<p>Participation au salon technologique le plus important de l\'année.</p>',
                'start_date': date(current_year, 9, 15),
                'end_date': date(current_year, 9, 18),
                'state': 'confirmed',
                'color': 4
            },
            {
                'name': 'Recherche & Développement IA',
                'code': 'RD-IA-2025',
                'description': '<p>Projet de recherche sur l\'intelligence artificielle appliquée.</p>',
                'start_date': date(current_year, 1, 1),
                'end_date': date(current_year, 12, 31),
                'state': 'active',
                'color': 5
            },
            {
                'name': 'Expansion Internationale',
                'code': 'EXPAND-INT-2025',
                'description': '<p>Ouverture de nouveaux marchés en Europe et Afrique.</p>',
                'start_date': date(current_year, 4, 1),
                'end_date': date(current_year, 11, 30),
                'state': 'active',
                'color': 6
            },
            {
                'name': 'Certification ISO 27001',
                'code': 'CERT-ISO-2025',
                'description': '<p>Processus de certification ISO 27001 pour la sécurité informatique.</p>',
                'start_date': date(current_year, 6, 1),
                'end_date': date(current_year, 12, 31),
                'state': 'active',
                'color': 7
            },
            {
                'name': 'Hackathon Innovation',
                'code': 'HACK-INNOV-2025',
                'description': '<p>Organisation d\'un hackathon pour stimuler l\'innovation interne.</p>',
                'start_date': date(current_year, 10, 15),
                'end_date': date(current_year, 10, 17),
                'state': 'draft',
                'color': 8
            }
        ]
        
        activities = []
        for activity_data in activities_data:
            activity = self.env['activity.financial'].create(activity_data)
            activities.append(activity)
        
        return activities

    def _create_budgets(self, activities, expense_categories):
        """Crée les budgets pour les activités"""
        budgets = []
        
        # Budgets par activité et catégorie
        budget_data = {
            'DEV-APP-2025': {
                'Frais de Personnel': 85000,
                'Matériel et Équipement': 15000,
                'Infrastructure IT': 12000,
                'Formation': 8000,
                'Autres': 5000
            },
            'CAMP-MKT-2025': {
                'Marketing et Communication': 45000,
                'Prestations Externes': 25000,
                'Événements': 15000,
                'Déplacements': 8000,
                'Fournitures Bureau': 2000
            },
            'FORM-SALES-2025': {
                'Formation': 20000,
                'Déplacements': 12000,
                'Matériel et Équipement': 8000,
                'Fournitures Bureau': 3000,
                'Autres': 2000
            },
            'SALON-TECH-2025': {
                'Événements': 35000,
                'Marketing et Communication': 18000,
                'Déplacements': 15000,
                'Matériel et Équipement': 10000,
                'Prestations Externes': 7000
            },
            'RD-IA-2025': {
                'Frais de Personnel': 120000,
                'Infrastructure IT': 35000,
                'Prestations Externes': 25000,
                'Formation': 15000,
                'Matériel et Équipement': 20000
            },
            'EXPAND-INT-2025': {
                'Marketing et Communication': 40000,
                'Déplacements': 30000,
                'Prestations Externes': 35000,
                'Frais de Personnel': 50000,
                'Événements': 20000
            },
            'CERT-ISO-2025': {
                'Prestations Externes': 25000,
                'Formation': 15000,
                'Infrastructure IT': 10000,
                'Fournitures Bureau': 3000,
                'Autres': 7000
            },
            'HACK-INNOV-2025': {
                'Événements': 12000,
                'Marketing et Communication': 8000,
                'Fournitures Bureau': 3000,
                'Prestations Externes': 5000,
                'Autres': 2000
            }
        }
        
        for activity in activities:
            if activity.code in budget_data:
                for cat_name, amount in budget_data[activity.code].items():
                    category = self.env['activity.expense.category'].search([('name', '=', cat_name)], limit=1)
                    if category:
                        budget = self.env['activity.budget'].create({
                            'activity_id': activity.id,
                            'category_id': category.id,
                            'amount': amount,
                            'warning_threshold': random.choice([75, 80, 85, 90]),
                            'sequence': category.sequence
                        })
                        budgets.append(budget)
        
        return budgets

    def _create_revenues(self, activities, revenue_categories, partners):
        """Crée les revenus pour les activités"""
        revenues = []
        clients = [p for p in partners if p.customer_rank > 0]
        
        # Données de revenus par activité
        revenue_data = {
            'DEV-APP-2025': [
                ('Contrat développement Phase 1', 'Ventes Produits', 45000, (1, 15)),
                ('Formation utilisateurs', 'Formations', 8000, (2, 28)),
                ('Maintenance annuelle', 'Prestations Services', 12000, (3, 15)),
                ('Contrat développement Phase 2', 'Ventes Produits', 55000, (4, 30)),
                ('Support technique', 'Prestations Services', 6000, (5, 15)),
                ('Licences logicielles', 'Licences', 15000, (6, 1)),
                ('Extension fonctionnalités', 'Ventes Produits', 25000, (7, 15))
            ],
            'CAMP-MKT-2025': [
                ('Subvention région marketing', 'Subventions', 20000, (2, 1)),
                ('Contrat publicité client A', 'Prestations Services', 15000, (2, 15)),
                ('Sponsoring événement', 'Sponsoring', 12000, (3, 1)),
                ('Prestations conseil marketing', 'Prestations Services', 18000, (4, 15)),
                ('Formation marketing digital', 'Formations', 8500, (5, 1)),
                ('Partenariat stratégique', 'Partenariats', 25000, (6, 15))
            ],
            'FORM-SALES-2025': [
                ('Contrat formation équipe A', 'Formations', 15000, (3, 1)),
                ('Formation coaching vente', 'Formations', 12000, (3, 15)),
                ('Certification équipe', 'Formations', 8000, (4, 1)),
                ('Formation avancée', 'Formations', 10000, (5, 15)),
                ('Évaluation performance', 'Prestations Services', 5000, (5, 30))
            ],
            'RD-IA-2025': [
                ('Subvention innovation', 'Subventions', 80000, (1, 15)),
                ('Contrat recherche université', 'Prestations Services', 35000, (2, 1)),
                ('Brevet technologique', 'Licences', 25000, (4, 15)),
                ('Partenariat tech', 'Partenariats', 40000, (5, 1)),
                ('Licence IA développée', 'Licences', 60000, (7, 1)),
                ('Formation IA externe', 'Formations', 15000, (8, 15))
            ],
            'EXPAND-INT-2025': [
                ('Contrat distribution Europe', 'Ventes Produits', 75000, (4, 15)),
                ('Partenariat Afrique', 'Partenariats', 45000, (5, 1)),
                ('Services consulting international', 'Prestations Services', 35000, (6, 15)),
                ('Formation équipes locales', 'Formations', 20000, (7, 1)),
                ('Contrat maintenance international', 'Prestations Services', 28000, (8, 15))
            ],
            'CERT-ISO-2025': [
                ('Audit de certification', 'Prestations Services', 18000, (6, 15)),
                ('Formation sécurité', 'Formations', 12000, (7, 1)),
                ('Conseil certification', 'Prestations Services', 15000, (8, 15)),
                ('Audit final', 'Prestations Services', 8000, (10, 1))
            ]
        }
        
        current_year = date.today().year
        
        for activity in activities:
            if activity.code in revenue_data:
                for rev_name, cat_name, amount, (month, day) in revenue_data[activity.code]:
                    category = self.env['activity.revenue.category'].search([('name', '=', cat_name)], limit=1)
                    client = random.choice(clients)
                    
                    # Ajouter un peu de variation aux montants
                    varied_amount = amount + random.randint(-amount//10, amount//10)
                    
                    revenue = self.env['activity.revenue'].create({
                        'name': rev_name,
                        'activity_id': activity.id,
                        'amount': varied_amount,
                        'date': date(current_year, month, day),
                        'category_id': category.id if category else False,
                        'partner_id': client.id,
                        'notes': f'<p>Revenu généré dans le cadre de {activity.name}</p>'
                    })
                    revenues.append(revenue)
        
        return revenues

    def _create_expenses(self, activities, expense_categories, partners):
        """Crée les dépenses pour les activités"""
        expenses = []
        suppliers = [p for p in partners if p.supplier_rank > 0]
        
        # Données de dépenses par activité
        expense_data = {
            'DEV-APP-2025': [
                ('Salaires développeurs Q1', 'Frais de Personnel', 28000, (3, 31), 'approved'),
                ('Serveurs cloud development', 'Infrastructure IT', 4500, (2, 15), 'approved'),
                ('Licences outils développement', 'Infrastructure IT', 3200, (1, 20), 'approved'),
                ('Formation React Native', 'Formation', 2800, (2, 10), 'approved'),
                ('Matériel développement', 'Matériel et Équipement', 8500, (1, 25), 'approved'),
                ('Salaires développeurs Q2', 'Frais de Personnel', 30000, (6, 30), 'approved'),
                ('Tests utilisateurs', 'Prestations Externes', 4500, (5, 15), 'approved'),
                ('Serveurs production', 'Infrastructure IT', 2800, (7, 1), 'approved'),
                ('Formation sécurité mobile', 'Formation', 1800, (4, 20), 'approved'),
                ('Audit code externe', 'Prestations Externes', 6500, (6, 15), 'submitted')
            ],
            'CAMP-MKT-2025': [
                ('Publicité Google Ads Q1', 'Marketing et Communication', 12000, (2, 28), 'approved'),
                ('Création contenu vidéo', 'Prestations Externes', 8500, (2, 15), 'approved'),
                ('Impression supports marketing', 'Marketing et Communication', 3200, (3, 10), 'approved'),
                ('Salaire chef de projet marketing', 'Frais de Personnel', 15000, (3, 31), 'approved'),
                ('Événement lancement produit', 'Événements', 18000, (4, 20), 'approved'),
                ('Publicité réseaux sociaux', 'Marketing et Communication', 6800, (5, 15), 'approved'),
                ('Analyse performance campagne', 'Prestations Externes', 4200, (6, 30), 'submitted'),
                ('Salon marketing digital', 'Événements', 7500, (6, 15), 'approved')
            ],
            'FORM-SALES-2025': [
                ('Formation techniques de vente', 'Formation', 8500, (3, 15), 'approved'),
                ('Déplacements formateurs', 'Déplacements', 4200, (3, 20), 'approved'),
                ('Matériel pédagogique', 'Fournitures Bureau', 2800, (3, 5), 'approved'),
                ('Coaching individuel équipe', 'Formation', 6500, (4, 15), 'approved'),
                ('Évaluation compétences', 'Prestations Externes', 3200, (5, 1), 'approved'),
                ('Certification équipe', 'Formation', 4800, (5, 30), 'approved'),
                ('Outils CRM formation', 'Infrastructure IT', 1800, (4, 10), 'approved')
            ],
            'RD-IA-2025': [
                ('Salaires équipe R&D Q1', 'Frais de Personnel', 45000, (3, 31), 'approved'),
                ('Serveurs calcul haute performance', 'Infrastructure IT', 18000, (1, 20), 'approved'),
                ('Licences frameworks IA', 'Infrastructure IT', 8500, (2, 1), 'approved'),
                ('Formation deep learning', 'Formation', 12000, (2, 28), 'approved'),
                ('Consultation expert IA', 'Prestations Externes', 15000, (3, 15), 'approved'),
                ('Matériel GPU développement', 'Matériel et Équipement', 25000, (4, 10), 'approved'),
                ('Salaires équipe R&D Q2', 'Frais de Personnel', 48000, (6, 30), 'approved'),
                ('Conférence IA internationale', 'Déplacements', 8500, (5, 20), 'approved'),
                ('Base de données training', 'Infrastructure IT', 6200, (6, 15), 'submitted'),
                ('Audit sécurité IA', 'Prestations Externes', 9500, (7, 30), 'submitted')
            ],
            'EXPAND-INT-2025': [
                ('Étude de marché Europe', 'Prestations Externes', 15000, (4, 15), 'approved'),
                ('Déplacements prospection', 'Déplacements', 8500, (5, 20), 'approved'),
                ('Traduction documentation', 'Prestations Externes', 6500, (5, 10), 'approved'),
                ('Événement lancement Europe', 'Événements', 22000, (6, 15), 'approved'),
                ('Marketing local Afrique', 'Marketing et Communication', 12000, (7, 1), 'approved'),
                ('Frais juridiques international', 'Prestations Externes', 9500, (6, 30), 'approved'),
                ('Formation équipes locales', 'Formation', 18000, (8, 15), 'submitted'),
                ('Infrastructure IT distante', 'Infrastructure IT', 14000, (7, 20), 'submitted')
            ],
            'CERT-ISO-2025': [
                ('Consultant ISO 27001', 'Prestations Externes', 18000, (6, 15), 'approved'),
                ('Formation sécurité équipe', 'Formation', 8500, (7, 1), 'approved'),
                ('Audit externe préparatoire', 'Prestations Externes', 6500, (8, 15), 'submitted'),
                ('Outils sécurité', 'Infrastructure IT', 4200, (7, 30), 'approved'),
                ('Documentation ISO', 'Fournitures Bureau', 1500, (6, 30), 'approved')
            ]
        }
        
        current_year = date.today().year
        
        for activity in activities:
            if activity.code in expense_data:
                for cat_name, amount in expense_data[activity.code].items():
                    category = self.env['activity.expense.category'].search([('name', '=', cat_name)], limit=1)
                    if category:
                        budget = self.env['activity.budget'].create({
                            'activity_id': activity.id,
                            'category_id': category.id,
                            'amount': amount,
                            'warning_threshold': random.choice([75, 80, 85, 90]),
                            'sequence': category.sequence,
                            'period_start': activity.start_date,
                            'period_end': activity.end_date
                        })
                        budgets.append(budget)
        
        return budgets

    def _create_expenses(self, activities, expense_categories, partners):
        """Crée les dépenses pour les activités"""
        expenses = []
        suppliers = [p for p in partners if p.supplier_rank > 0]
        current_year = date.today().year
        
        # Données de dépenses détaillées par activité
        expense_details = {
            'DEV-APP-2025': [
                ('Salaires développeurs janvier', 'Frais de Personnel', 14000, (1, 31), 'approved'),
                ('Salaires développeurs février', 'Frais de Personnel', 14500, (2, 28), 'approved'),
                ('Salaires développeurs mars', 'Frais de Personnel', 15000, (3, 31), 'approved'),
                ('Serveurs AWS développement', 'Infrastructure IT', 2200, (1, 15), 'approved'),
                ('Serveurs AWS février', 'Infrastructure IT', 2400, (2, 15), 'approved'),
                ('Licences IntelliJ', 'Infrastructure IT', 1200, (1, 5), 'approved'),
                ('Formation React Native équipe', 'Formation', 2800, (2, 10), 'approved'),
                ('MacBook Pro développeurs', 'Matériel et Équipement', 6500, (1, 20), 'approved'),
                ('Écrans externes', 'Matériel et Équipement', 1800, (2, 5), 'approved'),
                ('Tests utilisateurs beta', 'Prestations Externes', 4500, (5, 15), 'approved'),
                ('Salaires développeurs avril', 'Frais de Personnel', 15500, (4, 30), 'approved'),
                ('Serveurs production setup', 'Infrastructure IT', 2800, (7, 1), 'submitted'),
                ('Audit sécurité application', 'Prestations Externes', 6500, (6, 15), 'submitted'),
                ('Licences monitoring', 'Infrastructure IT', 800, (6, 30), 'draft')
            ],
            'CAMP-MKT-2025': [
                ('Google Ads janvier', 'Marketing et Communication', 4000, (1, 31), 'approved'),
                ('Google Ads février', 'Marketing et Communication', 4200, (2, 28), 'approved'),
                ('Google Ads mars', 'Marketing et Communication', 3800, (3, 31), 'approved'),
                ('Création vidéos promotionnelles', 'Prestations Externes', 8500, (2, 15), 'approved'),
                ('Impression flyers', 'Marketing et Communication', 1500, (3, 5), 'approved'),
                ('Impression roll-up', 'Marketing et Communication', 1700, (3, 10), 'approved'),
                ('Salaire chef projet marketing', 'Frais de Personnel', 15000, (3, 31), 'approved'),
                ('Événement lancement Q2', 'Événements', 18000, (4, 20), 'approved'),
                ('Facebook Ads avril', 'Marketing et Communication', 3200, (4, 30), 'approved'),
                ('LinkedIn Ads mai', 'Marketing et Communication', 3600, (5, 31), 'approved'),
                ('Analyse ROI campagne', 'Prestations Externes', 4200, (6, 30), 'submitted'),
                ('Salon marketing digital', 'Événements', 7500, (6, 15), 'approved')
            ],
            'FORM-SALES-2025': [
                ('Formation techniques vente moderne', 'Formation', 8500, (3, 15), 'approved'),
                ('Déplacement formateur Paris', 'Déplacements', 1800, (3, 16), 'approved'),
                ('Déplacement formateur Lyon', 'Déplacements', 1600, (3, 20), 'approved'),
                ('Déplacement équipe séminaire', 'Déplacements', 2400, (4, 5), 'approved'),
                ('Supports de formation', 'Fournitures Bureau', 1200, (3, 5), 'approved'),
                ('Tableau interactif formation', 'Matériel et Équipement', 2800, (3, 10), 'approved'),
                ('Coaching individuel 5 commerciaux', 'Formation', 6500, (4, 15), 'approved'),
                ('Évaluation compétences externes', 'Prestations Externes', 3200, (5, 1), 'approved'),
                ('Certification CRM', 'Formation', 4800, (5, 30), 'approved'),
                ('Matériel présentation', 'Fournitures Bureau', 800, (4, 25), 'approved')
            ],
            'RD-IA-2025': [
                ('Salaires équipe R&D janvier', 'Frais de Personnel', 22000, (1, 31), 'approved'),
                ('Salaires équipe R&D février', 'Frais de Personnel', 23000, (2, 28), 'approved'),
                ('Salaires équipe R&D mars', 'Frais de Personnel', 24000, (3, 31), 'approved'),
                ('Serveurs GPU cloud', 'Infrastructure IT', 8500, (1, 15), 'approved'),
                ('Licences TensorFlow Pro', 'Infrastructure IT', 4200, (1, 10), 'approved'),
                ('Formation deep learning avancé', 'Formation', 12000, (2, 20), 'approved'),
                ('Consultation expert MIT', 'Prestations Externes', 15000, (3, 15), 'approved'),
                ('Stations GPU développement', 'Matériel et Équipement', 18000, (4, 5), 'approved'),
                ('Cartes graphiques RTX', 'Matériel et Équipement', 7000, (4, 15), 'approved'),
                ('Conférence NeurIPS', 'Déplacements', 6500, (5, 15), 'approved'),
                ('Salaires équipe R&D avril', 'Frais de Personnel', 25000, (4, 30), 'approved'),
                ('Base données entraînement', 'Infrastructure IT', 6200, (6, 15), 'submitted'),
                ('Audit algorithmes', 'Prestations Externes', 9500, (7, 30), 'submitted')
            ],
            'EXPAND-INT-2025': [
                ('Étude marché européen', 'Prestations Externes', 15000, (4, 15), 'approved'),
                ('Mission prospection Allemagne', 'Déplacements', 4500, (5, 10), 'approved'),
                ('Mission prospection France', 'Déplacements', 3800, (5, 25), 'approved'),
                ('Traduction site web', 'Prestations Externes', 6500, (5, 5), 'approved'),
                ('Événement lancement Europe', 'Événements', 22000, (6, 15), 'approved'),
                ('Marketing digital local', 'Marketing et Communication', 8000, (7, 1), 'approved'),
                ('Conseil juridique international', 'Prestations Externes', 9500, (6, 30), 'approved'),
                ('Formation équipes Maroc', 'Formation', 12000, (8, 10), 'submitted'),
                ('Infrastructure IT distante', 'Infrastructure IT', 14000, (7, 20), 'submitted'),
                ('Partenariat distributeur', 'Prestations Externes', 5500, (8, 30), 'draft')
            ],
            'CERT-ISO-2025': [
                ('Consultant ISO 27001 phase 1', 'Prestations Externes', 9000, (6, 15), 'approved'),
                ('Consultant ISO 27001 phase 2', 'Prestations Externes', 9000, (8, 15), 'submitted'),
                ('Formation sécurité IT', 'Formation', 4500, (7, 1), 'approved'),
                ('Formation équipe qualité', 'Formation', 4000, (7, 15), 'approved'),
                ('Audit sécurité préparatoire', 'Prestations Externes', 6500, (8, 15), 'submitted'),
                ('Outils monitoring sécurité', 'Infrastructure IT', 3200, (7, 20), 'approved'),
                ('Documentation processus', 'Fournitures Bureau', 800, (6, 25), 'approved'),
                ('Certification finale', 'Prestations Externes', 4500, (11, 15), 'draft')
            ],
            'SALON-TECH-2025': [
                ('Réservation stand premium', 'Événements', 25000, (6, 1), 'approved'),
                ('Design stand personnalisé', 'Prestations Externes', 7000, (7, 15), 'submitted'),
                ('Matériel démonstration', 'Matériel et Équipement', 8500, (8, 20), 'submitted'),
                ('Déplacements équipe salon', 'Déplacements', 6500, (9, 10), 'draft'),
                ('Hôtel équipe 4 nuits', 'Déplacements', 4800, (9, 12), 'draft'),
                ('Supports marketing salon', 'Marketing et Communication', 3200, (8, 30), 'draft'),
                ('Goodies personnalisés', 'Marketing et Communication', 2800, (8, 25), 'draft')
            ],
            'HACK-INNOV-2025': [
                ('Location salle 3 jours', 'Événements', 4500, (10, 12), 'draft'),
                ('Restauration participants', 'Événements', 3200, (10, 15), 'draft'),
                ('Prix hackathon', 'Événements', 4300, (10, 17), 'draft'),
                ('Communication événement', 'Marketing et Communication', 2800, (9, 30), 'draft'),
                ('Matériel technique', 'Matériel et Équipement', 1800, (10, 10), 'draft'),
                ('Animation événement', 'Prestations Externes', 2500, (10, 14), 'draft')
            ]
        }
        
        for activity in activities:
            if activity.code in expense_details:
                for exp_name, cat_name, amount, (month, day), state in expense_details[activity.code]:
                    category = self.env['activity.expense.category'].search([('name', '=', cat_name)], limit=1)
                    supplier = random.choice(suppliers)
                    
                    # Ajouter une petite variation aux montants
                    varied_amount = amount + random.randint(-amount//20, amount//20)
                    
                    # Déterminer les dates d'approbation selon l'état
                    approved_by = None
                    approved_date = None
                    if state == 'approved':
                        approved_by = self.env.user.id
                        exp_date = date(current_year, month, day)
                        approved_date = datetime.combine(exp_date + timedelta(days=random.randint(1, 5)), 
                                                       datetime.min.time())
                    
                    expense = self.env['activity.expense'].create({
                        'name': exp_name,
                        'activity_id': activity.id,
                        'amount': varied_amount,
                        'date': date(current_year, month, day),
                        'category_id': category.id if category else False,
                        'partner_id': supplier.id,
                        'state': state,
                        'approved_by': approved_by,
                        'approved_date': approved_date,
                        'receipt_required': random.choice([True, False]),
                        'notes': f'<p>Dépense dans le cadre de {activity.name}</p>'
                    })
                    expenses.append(expense)
        
        return expenses

    @api.model
    def create_complete_demo_scenario(self):
        """Crée un scénario complet de démonstration avec données cohérentes"""
        
        # Supprimer les données existantes si nécessaire
        self._cleanup_demo_data()
        
        # Créer toutes les données
        result = self.create_demo_data()
        
        # Ajouter quelques données supplémentaires pour rendre le dashboard plus intéressant
        self._add_additional_demo_data()
        
        # Créer des alertes de test
        self._trigger_demo_alerts()
        
        return result

    def _cleanup_demo_data(self):
        """Nettoie les données de démonstration existantes"""
        # Attention: ceci supprime TOUTES les données - à utiliser uniquement en démo
        models_to_clean = [
            'activity.expense',
            'activity.revenue', 
            'activity.budget',
            'activity.financial',
            'activity.expense.category',
            'activity.revenue.category'
        ]
        
        for model_name in models_to_clean:
            if self.env[model_name].search([]):
                self.env[model_name].search([]).unlink()

    def _add_additional_demo_data(self):
        """Ajoute des données supplémentaires pour enrichir la démonstration"""
        
        # Ajouter quelques revenus et dépenses récents pour les graphiques
        activities = self.env['activity.financial'].search([('state', '=', 'active')])
        
        if activities:
            # Ajouter des revenus récents
            recent_revenues = [
                ('Vente licence supplémentaire', random.choice(activities), 8500, (8, 15)),
                ('Formation client urgent', random.choice(activities), 4200, (8, 20)),
                ('Support technique premium', random.choice(activities), 3800, (8, 25)),
            ]
            
            current_year = date.today().year
            revenue_categories = self.env['activity.revenue.category'].search([])
            partners = self.env['res.partner'].search([('customer_rank', '>', 0)])
            
            for rev_name, activity, amount, (month, day) in recent_revenues:
                self.env['activity.revenue'].create({
                    'name': rev_name,
                    'activity_id': activity.id,
                    'amount': amount,
                    'date': date(current_year, month, day),
                    'category_id': random.choice(revenue_categories).id,
                    'partner_id': random.choice(partners).id if partners else False
                })

    def _trigger_demo_alerts(self):
        """Déclenche des alertes pour la démonstration"""
        
        # Marquer quelques budgets comme dépassés
        budgets = self.env['activity.budget'].search([], limit=2)
        for budget in budgets:
            # Simuler un dépassement en ajoutant des dépenses
            excess_expense = self.env['activity.expense'].create({
                'name': f'Dépassement simulé - {budget.category_id.name}',
                'activity_id': budget.activity_id.id,
                'amount': budget.amount * 0.15,  # 15% de dépassement
                'date': fields.Date.today(),
                'category_id': budget.category_id.id,
                'state': 'approved',
                'approved_by': self.env.user.id,
                'approved_date': fields.Datetime.now()
            })

    @api.model
    def get_demo_statistics(self):
        """Retourne des statistiques sur les données de démonstration"""
        
        stats = {}
        
        # Compter les enregistrements
        stats['activities'] = self.env['activity.financial'].search_count([])
        stats['revenues'] = self.env['activity.revenue'].search_count([])
        stats['expenses'] = self.env['activity.expense'].search_count([])
        stats['budgets'] = self.env['activity.budget'].search_count([])
        stats['expense_categories'] = self.env['activity.expense.category'].search_count([])
        stats['revenue_categories'] = self.env['activity.revenue.category'].search_count([])
        
        # Calculer les totaux financiers
        activities = self.env['activity.financial'].search([])
        stats['total_revenue'] = sum(activities.mapped('total_revenue'))
        stats['total_expense'] = sum(activities.mapped('total_expense'))
        stats['total_budget'] = sum(activities.mapped('total_budget'))
        stats['net_result'] = stats['total_revenue'] - stats['total_expense']
        
        # États des activités
        states = self.env['activity.financial'].read_group(
            [], ['state'], ['state']
        )
        stats['activities_by_state'] = {s['state']: s['state_count'] for s in states}
        
        # États des dépenses
        expense_states = self.env['activity.expense'].read_group(
            [], ['state'], ['state']
        )
        stats['expenses_by_state'] = {s['state']: s['state_count'] for s in expense_states}
        
        return stats


# Script SQL pour insérer directement les données (alternative)
DEMO_DATA_SQL = """
-- Insertion des catégories de dépenses
INSERT INTO activity_expense_category (name, code, sequence, color, active, create_date, write_date, create_uid, write_uid) VALUES
('Marketing et Communication', 'MARKET', 10, 1, true, NOW(), NOW(), 1, 1),
('Frais de Personnel', 'STAFF', 20, 2, true, NOW(), NOW(), 1, 1),
('Matériel et Équipement', 'EQUIP', 30, 3, true, NOW(), NOW(), 1, 1),
('Déplacements', 'TRAVEL', 40, 4, true, NOW(), NOW(), 1, 1),
('Prestations Externes', 'EXTERN', 50, 5, true, NOW(), NOW(), 1, 1),
('Fournitures Bureau', 'OFFICE', 60, 6, true, NOW(), NOW(), 1, 1),
('Formation', 'TRAINING', 70, 7, true, NOW(), NOW(), 1, 1),
('Événements', 'EVENTS', 80, 8, true, NOW(), NOW(), 1, 1),
('Infrastructure IT', 'IT', 90, 9, true, NOW(), NOW(), 1, 1),
('Autres', 'OTHER', 100, 10, true, NOW(), NOW(), 1, 1);

-- Insertion des catégories de revenus
INSERT INTO activity_revenue_category (name, code, sequence, color, active, create_date, write_date, create_uid, write_uid) VALUES
('Ventes Produits', 'SALES', 10, 1, true, NOW(), NOW(), 1, 1),
('Prestations Services', 'SERVICES', 20, 2, true, NOW(), NOW(), 1, 1),
('Subventions', 'GRANTS', 30, 3, true, NOW(), NOW(), 1, 1),
('Sponsoring', 'SPONSOR', 40, 4, true, NOW(), NOW(), 1, 1),
('Formations', 'TRAINING', 50, 5, true, NOW(), NOW(), 1, 1),
('Licences', 'LICENSES', 60, 6, true, NOW(), NOW(), 1, 1),
('Partenariats', 'PARTNER', 70, 7, true, NOW(), NOW(), 1, 1),
('Autres Revenus', 'OTHER', 80, 8, true, NOW(), NOW(), 1, 1);

-- Note: Les autres insertions (activités, budgets, revenus, dépenses) 
-- devraient être générées dynamiquement via Python pour avoir des IDs corrects
-- et des relations cohérentes entre les tables.
"""


# Menu et actions XML pour accéder aux données de démonstration
DEMO_DATA_XML = '''
<odoo>
    <data>
        <!-- Menu pour les données de démonstration -->
        <menuitem id="menu_demo_data" 
                  name="Données Démo" 
                  parent="activity_financial.menu_activity_financial_root"
                  sequence="100"/>
        
        <!-- Action pour créer les données de démonstration -->
        <record id="action_create_demo_data" model="ir.actions.server">
            <field name="name">Créer Données Démo</field>
            <field name="model_id" ref="model_activity_financial_demo"/>
            <field name="state">code</field>
            <field name="code">
                result = model.create_complete_demo_scenario()
                action = {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Données de démonstration créées',
                        'message': f'Succès! {result["activities_created"]} activités, {result["revenues_created"]} revenus, {result["expenses_created"]} dépenses créés.',
                        'type': 'success',
                        'sticky': False,
                    }
                }
            </field>
        </record>
        
        <!-- Bouton dans le menu -->
        <menuitem id="menu_create_demo_data"
                  name="Créer Données Démo"
                  parent="menu_demo_data"
                  action="action_create_demo_data"
                  sequence="10"/>
        
        <!-- Action pour voir les statistiques -->
        <record id="action_demo_statistics" model="ir.actions.server">
            <field name="name">Statistiques Démo</field>
            <field name="model_id" ref="model_activity_financial_demo"/>
            <field name="state">code</field>
            <field name="code">
                stats = model.get_demo_statistics()
                message = f"""
                📊 Statistiques des données de démonstration:
                
                🏢 Activités: {stats['activities']}
                💰 Revenus: {stats['revenues']} ({stats['total_revenue']:,.0f} CFA)
                💸 Dépenses: {stats['expenses']} ({stats['total_expense']:,.0f} CFA)
                📋 Budgets: {stats['budgets']} ({stats['total_budget']:,.0f} CFA)
                
                📈 Résultat net: {stats['net_result']:,.0f} CFA
                
                États activités: {stats.get('activities_by_state', {})}
                États dépenses: {stats.get('expenses_by_state', {})}
                """
                
                action = {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Statistiques Données Démo',
                        'message': message,
                        'type': 'info',
                        'sticky': True,
                    }
                }
            </field>
        </record>
        
        <menuitem id="menu_demo_statistics"
                  name="Statistiques Démo"
                  parent="menu_demo_data"
                  action="action_demo_statistics"
                  sequence="20"/>
                  
        <!-- Action pour nettoyer les données -->
        <record id="action_cleanup_demo_data" model="ir.actions.server">
            <field name="name">Nettoyer Données Démo</field>
            <field name="model_id" ref="model_activity_financial_demo"/>
            <field name="state">code</field>
            <field name="code">
                model._cleanup_demo_data()
                action = {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Données nettoyées',
                        'message': 'Toutes les données de démonstration ont été supprimées.',
                        'type': 'warning',
                        'sticky': False,
                    }
                }
            </field>
        </record>
        
        <menuitem id="menu_cleanup_demo_data"
                  name="Nettoyer Données"
                  parent="menu_demo_data"
                  action="action_cleanup_demo_data"
                  sequence="30"/>
    </data>
</odoo>
'''