from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
import base64
import io
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)

class BudgetAnalysisWizard(models.TransientModel):
    _name = 'budget.analysis.wizard'
    _description = 'Assistant d\'Analyse Budgétaire'

    # Sélection des données
    activity_ids = fields.Many2many(
        'activity.financial', 
        string='Activités', 
        help="Laisser vide pour toutes les activités"
    )
    date_from = fields.Date(
        'Date de début', 
        required=True, 
        default=lambda self: fields.Date.today() - relativedelta(months=3)
    )
    date_to = fields.Date(
        'Date de fin', 
        required=True, 
        default=fields.Date.today
    )
    
    # Type d'analyse
    analysis_type = fields.Selection([
        ('variance', 'Analyse des écarts budgétaires'),
        ('trend', 'Analyse des tendances'),
        ('category', 'Analyse par catégorie'),
        ('performance', 'Analyse de performance'),
        ('forecast', 'Prévisions budgétaires'),
        ('comparative', 'Analyse comparative')
    ], string='Type d\'analyse', default='variance', required=True)
    
    # Options d'export
    export_format = fields.Selection([
        ('pdf', 'PDF (ReportLab)'),
        ('xlsx', 'Excel (xlsxwriter)'),
        ('csv', 'CSV')
    ], string='Format d\'export', default='pdf')
    
    include_charts = fields.Boolean('Inclure les graphiques', default=True)
    include_details = fields.Boolean('Inclure les détails', default=True)
    include_recommendations = fields.Boolean('Inclure les recommandations', default=True)
    
    # Filtres avancés
    min_variance_threshold = fields.Float('Seuil d\'écart minimum (%)', default=10.0)
    only_exceeded_budgets = fields.Boolean('Seulement les budgets dépassés')
    group_by_category = fields.Boolean('Grouper par catégorie', default=True)
    include_subcategories = fields.Boolean('Inclure les sous-catégories', default=False)
    
    # Options de présentation
    chart_style = fields.Selection([
        ('bar', 'Graphiques en barres'),
        ('pie', 'Graphiques circulaires'),
        ('line', 'Graphiques linéaires'),
        ('mixed', 'Graphiques mixtes')
    ], string='Style de graphiques', default='mixed')
    
    color_scheme = fields.Selection([
        ('professional', 'Professionnel (bleu/gris)'),
        ('vibrant', 'Vibrant (multicolore)'),
        ('monochrome', 'Monochrome'),
        ('corporate', 'Corporate (rouge/noir)')
    ], string='Schéma de couleurs', default='professional')

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from >= record.date_to:
                raise UserError(_("La date de fin doit être postérieure à la date de début."))
            
            # Vérifier que la période n'est pas trop longue (max 2 ans)
            if (record.date_to - record.date_from).days > 730:
                raise UserError(_("La période d'analyse ne peut pas dépasser 2 ans."))
    
    def generate_analysis(self):
        """Génère l'analyse budgétaire"""
        try:
            domain = self._get_analysis_domain()
            activities = self.env['activity.financial'].search(domain)
            
            if not activities:
                raise UserError(_("Aucune activité trouvée avec les critères sélectionnés."))
            
            analysis_data = self._compute_analysis_data(activities)
            
            if self.export_format == 'pdf':
                return self._generate_pdf_report_reportlab(activities, analysis_data)
            elif self.export_format == 'xlsx':
                return self._generate_xlsx_report_xlsxwriter(activities, analysis_data)
            else:
                return self._generate_csv_report(activities, analysis_data)
                
        except Exception as e:
            _logger.error(f"Erreur lors de la génération de l'analyse: {str(e)}")
            raise UserError(_("Erreur lors de la génération du rapport: %s") % str(e))
    
    def _get_analysis_domain(self):
        """Construit le domaine pour la recherche d'activités"""
        domain = [
            ('start_date', '<=', self.date_to),
            '|',
            ('end_date', '>=', self.date_from),
            ('end_date', '=', False)
        ]
        
        if self.activity_ids:
            domain.append(('id', 'in', self.activity_ids.ids))
        
        return domain
    
    def _compute_analysis_data(self, activities):
        """Calcule les données d'analyse"""
        budgets = self.env['activity.budget'].search([
            ('activity_id', 'in', activities.ids)
        ])
        
        if self.only_exceeded_budgets:
            budgets = budgets.filtered(lambda b: b.variance < 0)
        
        # Filtrer par seuil d'écart
        if self.min_variance_threshold > 0:
            budgets = budgets.filtered(
                lambda b: abs(b.variance_percent) >= self.min_variance_threshold
            )
        
        data = {
            'budgets': budgets,
            'activities': activities,
            'total_budget': sum(budgets.mapped('amount')),
            'total_spent': sum(budgets.mapped('spent_amount')),
            'total_variance': sum(budgets.mapped('variance')),
            'analysis_type': self.analysis_type,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'wizard': self,
        }
        
        # Analyses spécifiques
        if self.analysis_type == 'category':
            data['category_analysis'] = self._analyze_by_category(budgets)
        elif self.analysis_type == 'trend':
            data['trend_analysis'] = self._analyze_trends(budgets)
        elif self.analysis_type == 'performance':
            data['performance_analysis'] = self._analyze_performance(activities)
        elif self.analysis_type == 'forecast':
            data['forecast_analysis'] = self._analyze_forecast(budgets)
        elif self.analysis_type == 'comparative':
            data['comparative_analysis'] = self._analyze_comparative(activities)
        
        # Calculs de KPI
        data['kpis'] = self._calculate_kpis(budgets, activities)
        
        # Recommandations
        if self.include_recommendations:
            data['recommendations'] = self._generate_recommendations(data)
        
        return data
    
    def _analyze_by_category(self, budgets):
        """Analyse par catégorie"""
        categories = {}
        for budget in budgets:
            cat_name = budget.category_id.name or 'Non catégorisé'
            if cat_name not in categories:
                categories[cat_name] = {
                    'budgeted': 0,
                    'spent': 0,
                    'count': 0,
                    'variance': 0,
                    'variance_percent': 0,
                    'efficiency': 0
                }
            
            categories[cat_name]['budgeted'] += budget.amount
            categories[cat_name]['spent'] += budget.spent_amount
            categories[cat_name]['variance'] += budget.variance
            categories[cat_name]['count'] += 1
        
        # Calculer les pourcentages et efficacité
        for cat_data in categories.values():
            if cat_data['budgeted'] > 0:
                cat_data['variance_percent'] = (cat_data['variance'] / cat_data['budgeted']) * 100
                cat_data['efficiency'] = (cat_data['spent'] / cat_data['budgeted']) * 100
        
        return categories
    
    def _analyze_trends(self, budgets):
        """Analyse des tendances"""
        monthly_data = {}
        for budget in budgets:
            for expense in budget.activity_id.expense_ids.filtered(
                lambda e: e.category_id == budget.category_id and 
                         e.date >= self.date_from and 
                         e.date <= self.date_to
            ):
                month_key = expense.date.strftime('%Y-%m')
                if month_key not in monthly_data:
                    monthly_data[month_key] = {
                        'spent': 0, 
                        'count': 0, 
                        'budgeted': 0,
                        'variance': 0
                    }
                monthly_data[month_key]['spent'] += expense.amount
                monthly_data[month_key]['count'] += 1
        
        # Ajouter les données budgétaires par mois
        for budget in budgets:
            month_key = budget.activity_id.start_date.strftime('%Y-%m') if budget.activity_id.start_date else datetime.now().strftime('%Y-%m')
            if month_key in monthly_data:
                monthly_data[month_key]['budgeted'] += budget.amount
                monthly_data[month_key]['variance'] = monthly_data[month_key]['spent'] - monthly_data[month_key]['budgeted']
        
        return monthly_data
    
    def _analyze_performance(self, activities):
        """Analyse de performance"""
        performance = {}
        for activity in activities:
            roi = 0
            revenue_ratio = 0
            
            if activity.total_expense > 0:
                roi = ((activity.total_revenue - activity.total_expense) / activity.total_expense) * 100
                revenue_ratio = activity.total_revenue / activity.total_expense
            
            performance[activity.id] = {
                'name': activity.name,
                'roi': roi,
                'budget_efficiency': getattr(activity, 'budget_usage_percent', 0),
                'net_result': getattr(activity, 'net_result', activity.total_revenue - activity.total_expense),
                'revenue_per_expense': revenue_ratio,
                'total_revenue': activity.total_revenue,
                'total_expense': activity.total_expense,
                'profit_margin': (roi / (100 + roi)) * 100 if roi > -100 else -100
            }
        
        return performance
    
    def _analyze_forecast(self, budgets):
        """Analyse prévisionnelle"""
        forecast = {}
        current_period_days = (self.date_to - self.date_from).days
        
        for budget in budgets:
            if budget.spent_amount > 0:
                daily_burn_rate = budget.spent_amount / current_period_days
                remaining_budget = budget.amount - budget.spent_amount
                days_until_exhaustion = remaining_budget / daily_burn_rate if daily_burn_rate > 0 else float('inf')
                
                forecast[budget.id] = {
                    'budget_name': f"{budget.activity_id.name} - {budget.category_id.name}",
                    'daily_burn_rate': daily_burn_rate,
                    'remaining_budget': remaining_budget,
                    'days_until_exhaustion': days_until_exhaustion,
                    'projected_total': budget.spent_amount + (daily_burn_rate * (self.date_to - fields.Date.today()).days),
                    'risk_level': self._calculate_risk_level(days_until_exhaustion, remaining_budget, budget.amount)
                }
        
        return forecast
    
    def _analyze_comparative(self, activities):
        """Analyse comparative (période actuelle vs période précédente)"""
        previous_date_from = self.date_from - relativedelta(months=(self.date_to - self.date_from).days // 30)
        previous_date_to = self.date_from
        
        current_data = self._get_period_data(activities, self.date_from, self.date_to)
        previous_data = self._get_period_data(activities, previous_date_from, previous_date_to)
        
        comparative = {}
        for activity_id in current_data:
            current = current_data.get(activity_id, {})
            previous = previous_data.get(activity_id, {})
            
            comparative[activity_id] = {
                'activity_name': current.get('name', ''),
                'current_spent': current.get('spent', 0),
                'previous_spent': previous.get('spent', 0),
                'spent_change': current.get('spent', 0) - previous.get('spent', 0),
                'spent_change_percent': self._calculate_percentage_change(
                    previous.get('spent', 0), current.get('spent', 0)
                ),
                'current_budget': current.get('budget', 0),
                'previous_budget': previous.get('budget', 0),
                'budget_change': current.get('budget', 0) - previous.get('budget', 0)
            }
        
        return comparative
    
    def _get_period_data(self, activities, date_from, date_to):
        """Récupère les données pour une période donnée"""
        data = {}
        for activity in activities:
            budgets = activity.budget_ids.filtered(
                lambda b: b.activity_id.start_date <= date_to and 
                         (not b.activity_id.end_date or b.activity_id.end_date >= date_from)
            )
            
            expenses = activity.expense_ids.filtered(
                lambda e: e.date >= date_from and e.date <= date_to
            )
            
            data[activity.id] = {
                'name': activity.name,
                'budget': sum(budgets.mapped('amount')),
                'spent': sum(expenses.mapped('amount'))
            }
        
        return data
    
    def _calculate_risk_level(self, days_until_exhaustion, remaining_budget, total_budget):
        """Calcule le niveau de risque"""
        if remaining_budget <= 0:
            return 'critique'
        elif days_until_exhaustion < 30:
            return 'élevé'
        elif days_until_exhaustion < 90:
            return 'moyen'
        else:
            return 'faible'
    
    def _calculate_percentage_change(self, old_value, new_value):
        """Calcule le pourcentage de changement"""
        if old_value == 0:
            return 100 if new_value > 0 else 0
        return ((new_value - old_value) / old_value) * 100
    
    def _calculate_kpis(self, budgets, activities):
        """Calcule les indicateurs clés de performance"""
        total_budget = sum(budgets.mapped('amount'))
        total_spent = sum(budgets.mapped('spent_amount'))
        
        return {
            'budget_utilization': (total_spent / total_budget * 100) if total_budget > 0 else 0,
            'average_variance': sum(budgets.mapped('variance_percent')) / len(budgets) if budgets else 0,
            'exceeded_budgets_count': len(budgets.filtered(lambda b: b.variance < 0)),
            'exceeded_budgets_percent': (len(budgets.filtered(lambda b: b.variance < 0)) / len(budgets) * 100) if budgets else 0,
            'total_activities': len(activities),
            'active_budgets': len(budgets),
            'largest_overrun': min(budgets.mapped('variance')) if budgets else 0,
            'largest_underrun': max(budgets.mapped('variance')) if budgets else 0,
        }
    
    def _generate_recommendations(self, analysis_data):
        """Génère des recommandations basées sur l'analyse"""
        recommendations = []
        kpis = analysis_data['kpis']
        
        # Recommandations basées sur l'utilisation du budget
        if kpis['budget_utilization'] > 90:
            recommendations.append({
                'type': 'warning',
                'title': 'Utilisation budgétaire élevée',
                'description': 'Le taux d\'utilisation du budget dépasse 90%. Surveillez de près les dépenses restantes.',
                'priority': 'high'
            })
        elif kpis['budget_utilization'] < 50:
            recommendations.append({
                'type': 'info',
                'title': 'Sous-utilisation du budget',
                'description': 'Le budget n\'est utilisé qu\'à {}%. Évaluez les opportunités d\'investissement.'.format(
                    round(kpis['budget_utilization'], 1)
                ),
                'priority': 'medium'
            })
        
        # Recommandations basées sur les dépassements
        if kpis['exceeded_budgets_percent'] > 30:
            recommendations.append({
                'type': 'alert',
                'title': 'Nombreux dépassements budgétaires',
                'description': '{}% des budgets sont dépassés. Révision de la planification nécessaire.'.format(
                    round(kpis['exceeded_budgets_percent'], 1)
                ),
                'priority': 'high'
            })
        
        # Recommandations basées sur la variance
        if abs(kpis['average_variance']) > 20:
            recommendations.append({
                'type': 'warning',
                'title': 'Écarts budgétaires importants',
                'description': 'L\'écart moyen de {}% indique des problèmes de prévision.'.format(
                    round(kpis['average_variance'], 1)
                ),
                'priority': 'medium'
            })
        
        return recommendations
    
    def _generate_pdf_report_reportlab(self, activities, analysis_data):
        """Génère le rapport PDF avec ReportLab"""
        try:
            from reportlab.lib.pagesizes import A4, letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch, cm
            from reportlab.lib import colors
            from reportlab.graphics.shapes import Drawing
            from reportlab.graphics.charts.barcharts import VerticalBarChart
            from reportlab.graphics.charts.piecharts import Pie
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        except ImportError:
            raise UserError(_("ReportLab n'est pas installé. Installez-le avec: pip install reportlab"))
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        story = []
        
        # Styles personnalisés
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=12,
            textColor=colors.darkblue
        )
        
        # Page de titre
        story.append(Paragraph("ANALYSE BUDGÉTAIRE", title_style))
        story.append(Spacer(1, 0.5*inch))
        
        # Informations générales
        info_data = [
            ['Période d\'analyse:', f"{self.date_from.strftime('%d/%m/%Y')} - {self.date_to.strftime('%d/%m/%Y')}"],
            ['Type d\'analyse:', dict(self._fields['analysis_type'].selection)[self.analysis_type]],
            ['Nombre d\'activités:', str(len(activities))],
            ['Nombre de budgets:', str(len(analysis_data['budgets']))],
            ['Date de génération:', fields.Datetime.now().strftime('%d/%m/%Y %H:%M')]
        ]
        
        info_table = Table(info_data, colWidths=[4*cm, 8*cm])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(info_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Résumé exécutif
        story.append(Paragraph("RÉSUMÉ EXÉCUTIF", heading_style))
        
        kpis = analysis_data['kpis']
        summary_data = [
            ['Budget total alloué:', f"{analysis_data['total_budget']:,.2f} CFA"],
            ['Montant dépensé:', f"{analysis_data['total_spent']:,.2f} CFA"],
            ['Écart total:', f"{analysis_data['total_variance']:,.2f} CFA"],
            ['Taux d\'utilisation:', f"{kpis['budget_utilization']:.1f} %"],
            ['Budgets dépassés:', f"{kpis['exceeded_budgets_count']} ({kpis['exceeded_budgets_percent']:.1f}%)"]
        ]
        
        summary_table = Table(summary_data, colWidths=[6*cm, 6*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(summary_table)
        story.append(PageBreak())
        
        # Analyse détaillée
        if self.include_details:
            story.append(Paragraph("ANALYSE DÉTAILLÉE", heading_style))
            
            # Tableau des budgets
            budget_headers = ['Activité', 'Catégorie', 'Budget', 'Dépensé', 'Écart', 'Écart %']
            budget_data = [budget_headers]
            
            for budget in analysis_data['budgets']:
                budget_data.append([
                    budget.activity_id.name[:30],
                    budget.category_id.name[:20],
                    f"{budget.amount:,.0f} CFA",
                    f"{budget.spent_amount:,.0f} CFA",
                    f"{budget.variance:,.0f} CFA",
                    f"{budget.variance_percent:.1f}%"
                ])
            
            budget_table = Table(budget_data, colWidths=[4*cm, 3*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2*cm])
            budget_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            story.append(budget_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Graphiques
        if self.include_charts:
            story.append(Paragraph("GRAPHIQUES D'ANALYSE", heading_style))
            
            if self.analysis_type == 'category' and 'category_analysis' in analysis_data:
                chart = self._create_category_chart_reportlab(analysis_data['category_analysis'])
                story.append(chart)
                story.append(Spacer(1, 0.3*inch))
        
        # Recommandations
        if self.include_recommendations and 'recommendations' in analysis_data:
            story.append(PageBreak())
            story.append(Paragraph("RECOMMANDATIONS", heading_style))
            
            for rec in analysis_data['recommendations']:
                priority_color = colors.red if rec['priority'] == 'high' else colors.orange if rec['priority'] == 'medium' else colors.green
                rec_style = ParagraphStyle(
                    'RecommendationStyle',
                    parent=styles['Normal'],
                    leftIndent=20,
                    bulletIndent=10,
                    spaceAfter=10
                )
                story.append(Paragraph(f"<b>{rec['title']}</b>: {rec['description']}", rec_style))
        
        # Construction du PDF
        doc.build(story)
        buffer.seek(0)
        
        # Création de l'attachement
        filename = f"analyse_budgetaire_{self.analysis_type}_{fields.Date.today().strftime('%Y%m%d')}.pdf"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(buffer.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/pdf'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
    
    def _create_category_chart_reportlab(self, category_data):
        """Crée un graphique des catégories avec ReportLab"""
        try:
            from reportlab.graphics.shapes import Drawing
            from reportlab.graphics.charts.barcharts import VerticalBarChart
            from reportlab.lib import colors
        except ImportError:
            return Spacer(1, 0.1*inch)
        
        drawing = Drawing(400, 200)
        chart = VerticalBarChart()
        chart.x = 50
        chart.y = 50
        chart.height = 125
        chart.width = 300
        
        categories = list(category_data.keys())[:10]  # Limiter à 10 catégories
        spent_data = [category_data[cat]['spent'] for cat in categories]
        budget_data = [category_data[cat]['budgeted'] for cat in categories]
        
        chart.data = [spent_data, budget_data]
        chart.categoryAxis.categoryNames = categories
        chart.bars[0].fillColor = colors.lightblue
        chart.bars[1].fillColor = colors.darkblue
        
        drawing.add(chart)
        return drawing
    
    def _generate_xlsx_report_xlsxwriter(self, activities, analysis_data):
        """Génère le rapport Excel avec xlsxwriter"""
        try:
            import xlsxwriter
        except ImportError:
            raise UserError(_("xlsxwriter n'est pas installé. Installez-le avec: pip install xlsxwriter"))
        
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
        
        # Formats
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#1f4e79',
            'font_color': 'white'
        })
        
        header_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#4472c4',
            'font_color': 'white',
            'border': 1
        })
        
        cell_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })
        
        currency_format = workbook.add_format({
            'num_format': '#,##0.00 CFA',
            'align': 'right',
            'border': 1
        })
        
        percentage_format = workbook.add_format({
            'num_format': '0.00%',
            'align': 'center',
            'border': 1
        })
        
        # Feuille principale - Résumé
        summary_sheet = workbook.add_worksheet('Résumé')
        self._create_summary_sheet(summary_sheet, analysis_data, title_format, header_format, cell_format, currency_format)
        
        # Feuille détaillée - Budgets
        detail_sheet = workbook.add_worksheet('Détail Budgets')
        self._create_detail_sheet(detail_sheet, analysis_data, header_format, cell_format, currency_format, percentage_format)
        
        # Feuille KPIs
        kpi_sheet = workbook.add_worksheet('Indicateurs')
        self._create_kpi_sheet(kpi_sheet, analysis_data['kpis'], title_format, header_format, cell_format, percentage_format)
        
        # Feuille analyse spécifique
        if self.analysis_type == 'category' and 'category_analysis' in analysis_data:
            category_sheet = workbook.add_worksheet('Analyse Catégories')
            self._create_category_sheet(category_sheet, analysis_data['category_analysis'], header_format, cell_format, currency_format, percentage_format)
        
        elif self.analysis_type == 'trend' and 'trend_analysis' in analysis_data:
            trend_sheet = workbook.add_worksheet('Tendances')
            self._create_trend_sheet(trend_sheet, analysis_data['trend_analysis'], header_format, cell_format, currency_format)
        
        elif self.analysis_type == 'performance' and 'performance_analysis' in analysis_data:
            perf_sheet = workbook.add_worksheet('Performance')
            self._create_performance_sheet(perf_sheet, analysis_data['performance_analysis'], header_format, cell_format, currency_format, percentage_format)
        
        # Graphiques
        if self.include_charts:
            chart_sheet = workbook.add_worksheet('Graphiques')
            self._create_charts_xlsx(chart_sheet, workbook, analysis_data)
        
        # Recommandations
        if self.include_recommendations and 'recommendations' in analysis_data:
            rec_sheet = workbook.add_worksheet('Recommandations')
            self._create_recommendations_sheet(rec_sheet, analysis_data['recommendations'], title_format, header_format, cell_format)
        
        workbook.close()
        buffer.seek(0)
        
        # Création de l'attachement
        filename = f"analyse_budgetaire_{self.analysis_type}_{fields.Date.today().strftime('%Y%m%d')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(buffer.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
    
    def _create_summary_sheet(self, worksheet, analysis_data, title_format, header_format, cell_format, currency_format):
        """Crée la feuille de résumé"""
        # Titre
        worksheet.merge_range('A1:F1', 'RÉSUMÉ DE L\'ANALYSE BUDGÉTAIRE', title_format)
        
        # Informations générales
        row = 3
        worksheet.write(f'A{row}', 'Période:', header_format)
        worksheet.write(f'B{row}', f"{self.date_from.strftime('%d/%m/%Y')} - {self.date_to.strftime('%d/%m/%Y')}", cell_format)
        
        row += 1
        worksheet.write(f'A{row}', 'Type d\'analyse:', header_format)
        worksheet.write(f'B{row}', dict(self._fields['analysis_type'].selection)[self.analysis_type], cell_format)
        
        # Métriques principales
        row += 3
        worksheet.write(f'A{row}', 'MÉTRIQUES PRINCIPALES', header_format)
        worksheet.merge_range(f'A{row}:B{row}', 'MÉTRIQUES PRINCIPALES', header_format)
        
        row += 1
        metrics = [
            ('Budget Total:', analysis_data['total_budget']),
            ('Montant Dépensé:', analysis_data['total_spent']),
            ('Écart Total:', analysis_data['total_variance']),
            ('Taux d\'Utilisation:', analysis_data['kpis']['budget_utilization']/100),
        ]
        
        for metric_name, value in metrics:
            worksheet.write(f'A{row}', metric_name, header_format)
            if 'Taux' in metric_name:
                worksheet.write(f'B{row}', value, workbook.add_format({'num_format': '0.00%', 'border': 1}))
            else:
                worksheet.write(f'B{row}', value, currency_format)
            row += 1
        
        # Ajuster les largeurs de colonnes
        worksheet.set_column('A:A', 25)
        worksheet.set_column('B:B', 20)
    
    def _create_detail_sheet(self, worksheet, analysis_data, header_format, cell_format, currency_format, percentage_format):
        """Crée la feuille détaillée des budgets"""
        headers = ['Activité', 'Catégorie', 'Budget Alloué', 'Montant Dépensé', 'Écart', 'Écart %', 'Statut']
        
        # En-têtes
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        # Données
        row = 1
        for budget in analysis_data['budgets']:
            status = 'Dépassé' if budget.variance < 0 else 'Conforme'
            status_format = workbook.add_format({
                'bg_color': '#ffcccc' if budget.variance < 0 else '#ccffcc',
                'border': 1,
                'align': 'center'
            })
            
            worksheet.write(row, 0, budget.activity_id.name, cell_format)
            worksheet.write(row, 1, budget.category_id.name, cell_format)
            worksheet.write(row, 2, budget.amount, currency_format)
            worksheet.write(row, 3, budget.spent_amount, currency_format)
            worksheet.write(row, 4, budget.variance, currency_format)
            worksheet.write(row, 5, budget.variance_percent/100, percentage_format)
            worksheet.write(row, 6, status, status_format)
            row += 1
        
        # Ajuster les largeurs de colonnes
        column_widths = [30, 25, 15, 15, 15, 12, 12]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)
    
    def _create_kpi_sheet(self, worksheet, kpis, title_format, header_format, cell_format, percentage_format):
        """Crée la feuille des indicateurs"""
        worksheet.merge_range('A1:C1', 'INDICATEURS CLÉS DE PERFORMANCE', title_format)
        
        row = 3
        kpi_data = [
            ('Taux d\'Utilisation du Budget', kpis['budget_utilization']/100, percentage_format),
            ('Écart Moyen', kpis['average_variance']/100, percentage_format),
            ('Nombre de Budgets Dépassés', kpis['exceeded_budgets_count'], cell_format),
            ('% de Budgets Dépassés', kpis['exceeded_budgets_percent']/100, percentage_format),
            ('Nombre Total d\'Activités', kpis['total_activities'], cell_format),
            ('Budgets Actifs', kpis['active_budgets'], cell_format),
        ]
        
        # En-têtes
        worksheet.write(row, 0, 'Indicateur', header_format)
        worksheet.write(row, 1, 'Valeur', header_format)
        worksheet.write(row, 2, 'Interprétation', header_format)
        row += 1
        
        for kpi_name, value, format_type in kpi_data:
            worksheet.write(row, 0, kpi_name, cell_format)
            worksheet.write(row, 1, value, format_type)
            worksheet.write(row, 2, self._get_kpi_interpretation(kpi_name, value), cell_format)
            row += 1
        
        worksheet.set_column('A:A', 30)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:C', 40)
    
    def _create_category_sheet(self, worksheet, category_data, header_format, cell_format, currency_format, percentage_format):
        """Crée la feuille d'analyse par catégorie"""
        headers = ['Catégorie', 'Budget', 'Dépensé', 'Écart', 'Écart %', 'Efficacité', 'Nb Budgets']
        
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        row = 1
        for category, data in category_data.items():
            worksheet.write(row, 0, category, cell_format)
            worksheet.write(row, 1, data['budgeted'], currency_format)
            worksheet.write(row, 2, data['spent'], currency_format)
            worksheet.write(row, 3, data['variance'], currency_format)
            worksheet.write(row, 4, data['variance_percent']/100, percentage_format)
            worksheet.write(row, 5, data['efficiency']/100, percentage_format)
            worksheet.write(row, 6, data['count'], cell_format)
            row += 1
        
        # Graphique en secteurs
        if len(category_data) <= 10:  # Limiter pour la lisibilité
            chart = workbook.add_chart({'type': 'pie'})
            chart.add_series({
                'name': 'Répartition des dépenses par catégorie',
                'categories': f'=Analyse Catégories!$A$2:$A${row}',
                'values': f'=Analyse Catégories!$C$2:$C${row}',
            })
            chart.set_title({'name': 'Répartition des Dépenses par Catégorie'})
            worksheet.insert_chart('I2', chart)
        
        # Ajuster les largeurs
        column_widths = [25, 15, 15, 15, 12, 12, 12]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)
    
    def _create_trend_sheet(self, worksheet, trend_data, header_format, cell_format, currency_format):
        """Crée la feuille d'analyse des tendances"""
        headers = ['Mois', 'Budget', 'Dépensé', 'Écart', 'Nb Transactions']
        
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        row = 1
        sorted_months = sorted(trend_data.keys())
        for month in sorted_months:
            data = trend_data[month]
            worksheet.write(row, 0, month, cell_format)
            worksheet.write(row, 1, data.get('budgeted', 0), currency_format)
            worksheet.write(row, 2, data['spent'], currency_format)
            worksheet.write(row, 3, data.get('variance', 0), currency_format)
            worksheet.write(row, 4, data['count'], cell_format)
            row += 1
        
        # Graphique linéaire des tendances
        if len(sorted_months) > 1:
            chart = workbook.add_chart({'type': 'line'})
            chart.add_series({
                'name': 'Dépenses',
                'categories': f'=Tendances!$A$2:$A${row}',
                'values': f'=Tendances!$C$2:$C${row}',
                'line': {'color': 'blue'}
            })
            chart.add_series({
                'name': 'Budget',
                'categories': f'=Tendances!$A$2:$A${row}',
                'values': f'=Tendances!$B$2:$B${row}',
                'line': {'color': 'red'}
            })
            chart.set_title({'name': 'Évolution des Dépenses vs Budget'})
            chart.set_x_axis({'name': 'Mois'})
            chart.set_y_axis({'name': 'Montant (CFA)'})
            worksheet.insert_chart('G2', chart)
        
        column_widths = [15, 15, 15, 15, 15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)
    
    def _create_performance_sheet(self, worksheet, performance_data, header_format, cell_format, currency_format, percentage_format):
        """Crée la feuille d'analyse de performance"""
        headers = ['Activité', 'ROI', 'Efficacité Budget', 'Résultat Net', 'Revenus', 'Dépenses', 'Marge']
        
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        row = 1
        for activity_id, data in performance_data.items():
            worksheet.write(row, 0, data['name'], cell_format)
            worksheet.write(row, 1, data['roi']/100, percentage_format)
            worksheet.write(row, 2, data['budget_efficiency']/100, percentage_format)
            worksheet.write(row, 3, data['net_result'], currency_format)
            worksheet.write(row, 4, data['total_revenue'], currency_format)
            worksheet.write(row, 5, data['total_expense'], currency_format)
            worksheet.write(row, 6, data['profit_margin']/100, percentage_format)
            row += 1
        
        # Graphique de performance
        if len(performance_data) > 0:
            chart = workbook.add_chart({'type': 'column'})
            chart.add_series({
                'name': 'ROI',
                'categories': f'=Performance!$A$2:$A${row}',
                'values': f'=Performance!$B$2:$B${row}',
            })
            chart.set_title({'name': 'ROI par Activité'})
            chart.set_x_axis({'name': 'Activités'})
            chart.set_y_axis({'name': 'ROI (%)'})
            worksheet.insert_chart('I2', chart)
        
        column_widths = [25, 12, 15, 15, 15, 15, 12]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)
    
    def _create_charts_xlsx(self, worksheet, workbook, analysis_data):
        """Crée les graphiques dans Excel"""
        worksheet.write('A1', 'GRAPHIQUES D\'ANALYSE', workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center'
        }))
        
        # Graphique de répartition budget vs dépensé
        chart1 = workbook.add_chart({'type': 'column'})
        
        # Préparer les données pour le graphique
        budget_summary = [
            ['Type', 'Montant'],
            ['Budget Total', analysis_data['total_budget']],
            ['Montant Dépensé', analysis_data['total_spent']],
            ['Écart', abs(analysis_data['total_variance'])]
        ]
        
        for row_idx, row_data in enumerate(budget_summary):
            for col_idx, value in enumerate(row_data):
                worksheet.write(row_idx + 3, col_idx, value)
        
        chart1.add_series({
            'name': 'Analyse Budgétaire',
            'categories': '=Graphiques!$A$5:$A$6',
            'values': '=Graphiques!$B$5:$B$6',
        })
        chart1.set_title({'name': 'Budget vs Dépenses'})
        worksheet.insert_chart('D3', chart1)
        
        # Graphique des écarts si analyse par catégorie
        if 'category_analysis' in analysis_data:
            chart2 = workbook.add_chart({'type': 'bar'})
            
            row_start = 10
            worksheet.write(row_start, 0, 'Catégorie', workbook.add_format({'bold': True}))
            worksheet.write(row_start, 1, 'Écart', workbook.add_format({'bold': True}))
            
            row = row_start + 1
            for category, data in list(analysis_data['category_analysis'].items())[:10]:
                worksheet.write(row, 0, category)
                worksheet.write(row, 1, data['variance'])
                row += 1
            
            chart2.add_series({
                'name': 'Écarts par Catégorie',
                'categories': f'=Graphiques!$A${row_start+2}:$A${row}',
                'values': f'=Graphiques!$B${row_start+2}:$B${row}',
            })
            chart2.set_title({'name': 'Écarts Budgétaires par Catégorie'})
            worksheet.insert_chart('D15', chart2)
    
    def _create_recommendations_sheet(self, worksheet, recommendations, title_format, header_format, cell_format):
        """Crée la feuille des recommandations"""
        worksheet.merge_range('A1:D1', 'RECOMMANDATIONS', title_format)
        
        # En-têtes
        headers = ['Priorité', 'Type', 'Titre', 'Description']
        for col, header in enumerate(headers):
            worksheet.write(2, col, header, header_format)
        
        # Données des recommandations
        row = 3
        priority_colors = {
            'high': '#ffcccc',
            'medium': '#ffffcc',
            'low': '#ccffcc'
        }
        
        for rec in recommendations:
            priority_format = workbook.add_format({
                'bg_color': priority_colors.get(rec['priority'], '#ffffff'),
                'border': 1,
                'align': 'center'
            })
            
            worksheet.write(row, 0, rec['priority'].upper(), priority_format)
            worksheet.write(row, 1, rec['type'].title(), cell_format)
            worksheet.write(row, 2, rec['title'], cell_format)
            worksheet.write(row, 3, rec['description'], cell_format)
            row += 1
        
        # Ajuster les largeurs
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:C', 30)
        worksheet.set_column('D:D', 50)
    
    def _get_kpi_interpretation(self, kpi_name, value):
        """Retourne l'interprétation d'un KPI"""
        if 'Utilisation' in kpi_name:
            if isinstance(value, (int, float)):
                actual_value = value * 100 if value <= 1 else value
                if actual_value > 90:
                    return 'Utilisation très élevée - Attention'
                elif actual_value > 70:
                    return 'Utilisation normale'
                else:
                    return 'Sous-utilisation du budget'
        
        elif 'Dépassés' in kpi_name and 'Nb' not in kpi_name:
            if isinstance(value, (int, float)):
                actual_value = value * 100 if value <= 1 else value
                if actual_value > 30:
                    return 'Trop de dépassements'
                elif actual_value > 10:
                    return 'Dépassements modérés'
                else:
                    return 'Bonne maîtrise budgétaire'
        
        elif 'Écart' in kpi_name:
            if isinstance(value, (int, float)):
                actual_value = abs(value * 100 if value <= 1 else value)
                if actual_value > 20:
                    return 'Écarts importants - Révision nécessaire'
                elif actual_value > 10:
                    return 'Écarts modérés'
                else:
                    return 'Prévisions précises'
        
        return 'Voir analyse détaillée'
    
    def _generate_csv_report(self, activities, analysis_data):
        """Génère le rapport CSV"""
        import csv
        
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=';', quotechar='"')
        
        # En-tête du fichier
        writer.writerow(['# ANALYSE BUDGÉTAIRE'])
        writer.writerow([f'# Période: {self.date_from} - {self.date_to}'])
        writer.writerow([f'# Type: {dict(self._fields["analysis_type"].selection)[self.analysis_type]}'])
        writer.writerow([f'# Généré le: {fields.Datetime.now()}'])
        writer.writerow([])
        
        # Résumé
        writer.writerow(['## RÉSUMÉ'])
        writer.writerow(['Métrique', 'Valeur'])
        writer.writerow(['Budget Total', f'{analysis_data["total_budget"]:.2f}'])
        writer.writerow(['Montant Dépensé', f'{analysis_data["total_spent"]:.2f}'])
        writer.writerow(['Écart Total', f'{analysis_data["total_variance"]:.2f}'])
        writer.writerow(['Taux Utilisation %', f'{analysis_data["kpis"]["budget_utilization"]:.2f}'])
        writer.writerow([])
        
        # Détail des budgets
        writer.writerow(['## DÉTAIL DES BUDGETS'])
        writer.writerow(['Activité', 'Catégorie', 'Budget', 'Dépensé', 'Écart', 'Écart %'])
        
        for budget in analysis_data['budgets']:
            writer.writerow([
                budget.activity_id.name,
                budget.category_id.name,
                f'{budget.amount:.2f}',
                f'{budget.spent_amount:.2f}',
                f'{budget.variance:.2f}',
                f'{budget.variance_percent:.2f}'
            ])
        
        # Analyse spécifique selon le type
        if self.analysis_type == 'category' and 'category_analysis' in analysis_data:
            writer.writerow([])
            writer.writerow(['## ANALYSE PAR CATÉGORIE'])
            writer.writerow(['Catégorie', 'Budget', 'Dépensé', 'Écart', 'Écart %', 'Efficacité %'])
            
            for category, data in analysis_data['category_analysis'].items():
                writer.writerow([
                    category,
                    f'{data["budgeted"]:.2f}',
                    f'{data["spent"]:.2f}',
                    f'{data["variance"]:.2f}',
                    f'{data["variance_percent"]:.2f}',
                    f'{data["efficiency"]:.2f}'
                ])
        
        # Conversion en bytes pour l'attachement
        csv_content = buffer.getvalue()
        buffer.close()
        
        filename = f"analyse_budgetaire_{self.analysis_type}_{fields.Date.today().strftime('%Y%m%d')}.csv"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(csv_content.encode('utf-8')),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'text/csv'
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
    
    def preview_analysis(self):
        """Aperçu de l'analyse sans export"""
        domain = self._get_analysis_domain()
        activities = self.env['activity.financial'].search(domain)
        
        if not activities:
            raise UserError(_("Aucune activité trouvée avec les critères sélectionnés."))
        
        analysis_data = self._compute_analysis_data(activities)
        
        return {
            'name': _('Aperçu de l\'Analyse Budgétaire'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'budget.analysis.preview',
            'target': 'new',
            'context': {
                'default_analysis_data': analysis_data,
                'default_wizard_id': self.id
            }
        }
    
    def open_detailed_view(self):
        """Ouvre une vue détaillée des résultats"""
        domain = self._get_analysis_domain()
        activities = self.env['activity.financial'].search(domain)
        
        return {
            'name': _('Activités Analysées'),
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'activity.financial',
            'domain': [('id', 'in', activities.ids)],
            'context': {
                'search_default_group_by_category': self.group_by_category,
                'analysis_period_from': self.date_from,
                'analysis_period_to': self.date_to
            }
        }


class BudgetAnalysisPreview(models.TransientModel):
    """Modèle pour l'aperçu de l'analyse"""
    _name = 'budget.analysis.preview'
    _description = 'Aperçu Analyse Budgétaire'
    
    wizard_id = fields.Many2one('budget.analysis.wizard', string='Assistant')
    analysis_data = fields.Text('Données d\'analyse', readonly=True)
    
    # Champs calculés pour l'affichage
    total_budget = fields.Float('Budget Total', readonly=True)
    total_spent = fields.Float('Montant Dépensé', readonly=True)
    total_variance = fields.Float('Écart Total', readonly=True)
    budget_utilization = fields.Float('Taux d\'Utilisation (%)', readonly=True)
    exceeded_budgets_count = fields.Integer('Budgets Dépassés', readonly=True)
    
    @api.model
    def default_get(self, fields_list):
        """Initialise les valeurs par défaut"""
        defaults = super().default_get(fields_list)
        
        if 'analysis_data' in self.env.context:
            data = self.env.context['analysis_data']
            defaults.update({
                'total_budget': data.get('total_budget', 0),
                'total_spent': data.get('total_spent', 0),
                'total_variance': data.get('total_variance', 0),
                'budget_utilization': data.get('kpis', {}).get('budget_utilization', 0),
                'exceeded_budgets_count': data.get('kpis', {}).get('exceeded_budgets_count', 0),
            })
        
        return defaults
    
    def generate_full_report(self):
        """Génère le rapport complet depuis l'aperçu"""
        if self.wizard_id:
            return self.wizard_id.generate_analysis()
        else:
            raise UserError(_("Assistant d'analyse non trouvé."))