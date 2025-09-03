from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class BudgetAnalysisCategory(models.Model):
    """Catégories pour organiser les analyses budgétaires"""
    _name = 'budget.analysis.category'
    _description = 'Catégorie d\'Analyse Budgétaire'
    _order = 'sequence, name'

    name = fields.Char('Nom', required=True)
    code = fields.Char('Code', required=True, size=10)
    description = fields.Text('Description')
    color = fields.Char('Couleur', size=7, default='#1f77b4')
    sequence = fields.Integer('Séquence', default=10)
    active = fields.Boolean('Actif', default=True)
    
    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code de catégorie doit être unique.')
    ]


class BudgetAnalysisTemplate(models.Model):
    """Templates pré-configurés pour les analyses"""
    _name = 'budget.analysis.template'
    _description = 'Template d\'Analyse Budgétaire'

    name = fields.Char('Nom du Template', required=True)
    analysis_type = fields.Selection([
        ('variance', 'Analyse des écarts budgétaires'),
        ('trend', 'Analyse des tendances'),
        ('category', 'Analyse par catégorie'),
        ('performance', 'Analyse de performance'),
        ('forecast', 'Prévisions budgétaires'),
        ('comparative', 'Analyse comparative')
    ], string='Type d\'analyse', required=True)
    
    period_type = fields.Selection([
        ('week', 'Hebdomadaire'),
        ('month', 'Mensuelle'),
        ('quarter', 'Trimestrielle'),
        ('semester', 'Semestrielle'),
        ('year', 'Annuelle'),
        ('custom', 'Personnalisée')
    ], string='Période type', default='month')
    
    export_format = fields.Selection([
        ('pdf', 'PDF'),
        ('xlsx', 'Excel'),
        ('csv', 'CSV')
    ], string='Format par défaut', default='pdf')
    
    include_charts = fields.Boolean('Inclure graphiques', default=True)
    include_details = fields.Boolean('Inclure détails', default=True)
    include_recommendations = fields.Boolean('Inclure recommandations', default=True)
    
    min_variance_threshold = fields.Float('Seuil d\'écart (%)', default=10.0)
    only_exceeded_budgets = fields.Boolean('Budgets dépassés uniquement')
    
    category_ids = fields.Many2many(
        'budget.analysis.category',
        string='Catégories par défaut'
    )
    
    description = fields.Text('Description')
    active = fields.Boolean('Actif', default=True)
    
    def apply_template(self, wizard_id):
        """Applique le template à un assistant d'analyse"""
        wizard = self.env['budget.analysis.wizard'].browse(wizard_id)
        wizard.write({
            'analysis_type': self.analysis_type,
            'export_format': self.export_format,
            'include_charts': self.include_charts,
            'include_details': self.include_details,
            'include_recommendations': self.include_recommendations,
            'min_variance_threshold': self.min_variance_threshold,
            'only_exceeded_budgets': self.only_exceeded_budgets,
        })
        return True


class BudgetAnalysisAlert(models.Model):
    """Système d'alertes pour les analyses budgétaires"""
    _name = 'budget.analysis.alert'
    _description = 'Alerte d\'Analyse Budgétaire'
    _order = 'create_date desc'

    name = fields.Char('Titre de l\'alerte', required=True)
    alert_type = fields.Selection([
        ('overrun', 'Dépassement budgétaire'),
        ('underrun', 'Sous-consommation'),
        ('variance', 'Écart important'),
        ('forecast', 'Alerte prévisionnelle'),
        ('performance', 'Performance dégradée')
    ], string='Type d\'alerte', required=True)
    
    severity = fields.Selection([
        ('low', 'Faible'),
        ('medium', 'Moyenne'),
        ('high', 'Élevée'),
        ('critical', 'Critique')
    ], string='Sévérité', default='medium')
    
    message = fields.Text('Message', required=True)
    budget_id = fields.Many2one('activity.budget', string='Budget concerné')
    activity_id = fields.Many2one('activity.financial', string='Activité concernée')
    
    state = fields.Selection([
        ('new', 'Nouvelle'),
        ('acknowledged', 'Acquittée'),
        ('resolved', 'Résolue'),
        ('dismissed', 'Rejetée')
    ], string='État', default='new')
    
    acknowledged_by = fields.Many2one('res.users', string='Acquittée par')
    acknowledged_date = fields.Datetime('Date d\'acquittement')
    resolution_notes = fields.Text('Notes de résolution')
    
    def action_acknowledge(self):
        """Marque l'alerte comme acquittée"""
        self.write({
            'state': 'acknowledged',
            'acknowledged_by': self.env.user.id,
            'acknowledged_date': fields.Datetime.now()
        })
    
    def action_resolve(self):
        """Marque l'alerte comme résolue"""
        self.write({'state': 'resolved'})
    
    def action_dismiss(self):
        """Rejette l'alerte"""
        self.write({'state': 'dismissed'})


class BudgetAnalysisHistory(models.Model):
    """Historique des analyses générées"""
    _name = 'budget.analysis.history'
    _description = 'Historique des Analyses Budgétaires'
    _order = 'create_date desc'

    name = fields.Char('Nom de l\'analyse', required=True)
    analysis_type = fields.Selection([
        ('variance', 'Analyse des écarts budgétaires'),
        ('trend', 'Analyse des tendances'),
        ('category', 'Analyse par catégorie'),
        ('performance', 'Analyse de performance'),
        ('forecast', 'Prévisions budgétaires'),
        ('comparative', 'Analyse comparative')
    ], string='Type d\'analyse')
    
    date_from = fields.Date('Date de début')
    date_to = fields.Date('Date de fin')
    export_format = fields.Char('Format d\'export')
    
    activity_count = fields.Integer('Nombre d\'activités')
    budget_count = fields.Integer('Nombre de budgets')
    
    total_budget = fields.Monetary('Budget total')
    total_spent = fields.Monetary('Montant dépensé')
    total_variance = fields.Monetary('Écart total')
    
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id
    )
    
    attachment_id = fields.Many2one('ir.attachment', string='Fichier généré')
    user_id = fields.Many2one('res.users', string='Utilisateur', default=lambda self: self.env.user)
    
    generation_time = fields.Float('Temps de génération (s)')
    file_size = fields.Integer('Taille du fichier (bytes)')
    
    @api.model
    def create_from_wizard(self, wizard, attachment=None):
        """Crée un enregistrement d'historique depuis un assistant"""
        analysis_data = wizard._compute_analysis_data(wizard._get_activities())
        
        return self.create({
            'name': f"{dict(wizard._fields['analysis_type'].selection)[wizard.analysis_type]} - {wizard.date_from} à {wizard.date_to}",
            'analysis_type': wizard.analysis_type,
            'date_from': wizard.date_from,
            'date_to': wizard.date_to,
            'export_format': wizard.export_format,
            'activity_count': len(analysis_data.get('activities', [])),
            'budget_count': len(analysis_data.get('budgets', [])),
            'total_budget': analysis_data.get('total_budget', 0),
            'total_spent': analysis_data.get('total_spent', 0),
            'total_variance': analysis_data.get('total_variance', 0),
            'attachment_id': attachment.id if attachment else None,
            'file_size': len(attachment.datas) if attachment and attachment.datas else 0,
        })


class BudgetAnalysisKPI(models.Model):
    """KPIs calculés pour les analyses"""
    _name = 'budget.analysis.kpi'
    _description = 'KPI d\'Analyse Budgétaire'

    name = fields.Char('Nom du KPI', required=True)
    code = fields.Char('Code', required=True)
    description = fields.Text('Description')
    
    kpi_type = fields.Selection([
        ('percentage', 'Pourcentage'),
        ('amount', 'Montant'),
        ('count', 'Nombre'),
        ('ratio', 'Ratio'),
        ('index', 'Indice')
    ], string='Type de KPI', default='percentage')
    
    calculation_method = fields.Text('Méthode de calcul')
    target_value = fields.Float('Valeur cible')
    warning_threshold = fields.Float('Seuil d\'alerte')
    critical_threshold = fields.Float('Seuil critique')
    
    active = fields.Boolean('Actif', default=True)
    sequence = fields.Integer('Séquence', default=10)
    
    def calculate_kpi(self, analysis_data):
        """Calcule la valeur du KPI pour des données d'analyse"""
        # Implémentation spécifique selon le code du KPI
        if self.code == 'BUDGET_UTILIZATION':
            total_budget = analysis_data.get('total_budget', 0)
            total_spent = analysis_data.get('total_spent', 0)
            return (total_spent / total_budget * 100) if total_budget > 0 else 0
        
        elif self.code == 'VARIANCE_AVERAGE':
            budgets = analysis_data.get('budgets', [])
            if budgets:
                return sum(b.variance_percent for b in budgets) / len(budgets)
            return 0
        
        elif self.code == 'OVERRUN_RATE':
            budgets = analysis_data.get('budgets', [])
            if budgets:
                overrun_count = len([b for b in budgets if b.variance < 0])
                return (overrun_count / len(budgets)) * 100
            return 0
        
        # Autres KPIs...
        return 0


class BudgetAnalysisDashboard(models.Model):
    """Tableau de bord pour les analyses budgétaires"""
    _name = 'budget.analysis.dashboard'
    _description = 'Tableau de Bord Analyse Budgétaire'

    name = fields.Char('Nom du tableau de bord', required=True)
    user_id = fields.Many2one('res.users', string='Utilisateur', default=lambda self: self.env.user)
    
    kpi_ids = fields.Many2many('budget.analysis.kpi', string='KPIs à afficher')
    
    refresh_frequency = fields.Selection([
        ('manual', 'Manuel'),
        ('daily', 'Quotidien'),
        ('weekly', 'Hebdomadaire'),
        ('monthly', 'Mensuel')
    ], string='Fréquence de rafraîchissement', default='manual')
    
    last_refresh = fields.Datetime('Dernière mise à jour')
    auto_refresh = fields.Boolean('Mise à jour automatique')
    
    layout = fields.Selection([
        ('grid', 'Grille'),
        ('list', 'Liste'),
        ('cards', 'Cartes')
    ], string='Mise en page', default='cards')
    
    active = fields.Boolean('Actif', default=True)
    
    def refresh_dashboard(self):
        """Actualise les données du tableau de bord"""
        self.last_refresh = fields.Datetime.now()
        # Logique de rafraîchissement des KPIs
        return True


class BudgetAnalysisComparison(models.Model):
    """Comparaisons entre différentes analyses"""
    _name = 'budget.analysis.comparison'
    _description = 'Comparaison d\'Analyses Budgétaires'

    name = fields.Char('Nom de la comparaison', required=True)
    
    analysis_1_id = fields.Many2one('budget.analysis.history', string='Analyse 1', required=True)
    analysis_2_id = fields.Many2one('budget.analysis.history', string='Analyse 2', required=True)
    
    comparison_type = fields.Selection([
        ('period', 'Comparaison temporelle'),
        ('activity', 'Comparaison par activité'),
        ('category', 'Comparaison par catégorie'),
        ('budget', 'Comparaison budgétaire')
    ], string='Type de comparaison', default='period')
    
    variance_analysis = fields.Text('Analyse des écarts')
    trend_analysis = fields.Text('Analyse des tendances')
    performance_delta = fields.Float('Delta de performance (%)')
    
    conclusions = fields.Text('Conclusions')
    recommendations = fields.Text('Recommandations')
    
    def compute_comparison(self):
        """Calcule la comparaison entre les deux analyses"""
        # Logique de comparaison
        if self.analysis_1_id and self.analysis_2_id:
            delta_budget = self.analysis_2_id.total_budget - self.analysis_1_id.total_budget
            delta_spent = self.analysis_2_id.total_spent - self.analysis_1_id.total_spent
            
            if self.analysis_1_id.total_budget > 0:
                self.performance_delta = (delta_spent / self.analysis_1_id.total_budget) * 100
            
            # Génération automatique de conclusions
            conclusions = []
            if delta_budget > 0:
                conclusions.append(f"Augmentation du budget de {delta_budget:,.2f}CFA")
            if delta_spent > 0:
                conclusions.append(f"Augmentation des dépenses de {delta_spent:,.2f}CFA")
            
            self.conclusions = '\n'.join(conclusions)