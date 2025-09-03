from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import logging
import base64
import io
import tempfile
import os

# Imports pour les exports
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.platypus.frames import Frame
    from reportlab.platypus.doctemplate import PageTemplate
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.linecharts import HorizontalLineChart
    from reportlab.graphics.charts.piecharts import Pie
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import xlsxwriter
    XLSXWRITER_AVAILABLE = True
except ImportError:
    XLSXWRITER_AVAILABLE = False

_logger = logging.getLogger(__name__)

class ActivityFinancial(models.Model):
    _name = 'activity.financial'
    _description = 'Activité Financière'
    _order = 'create_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'display_name'

    # Champs de base
    name = fields.Char('Nom de l\'activité', required=True, tracking=True)
    code = fields.Char('Code', required=True, default=lambda self: _('New'), 
                       copy=False, tracking=True)
    display_name = fields.Char('Nom complet', compute='_compute_display_name', store=True)
    description = fields.Html('Description')
    
    # Dates
    start_date = fields.Date('Date de début', required=True, tracking=True)
    end_date = fields.Date('Date de fin', tracking=True)
    
    # Responsabilité
    responsible_id = fields.Many2one('res.users', 'Responsable', 
                                   default=lambda self: self.env.user,
                                   tracking=True)
    company_id = fields.Many2one('res.company', 'Société', 
                                default=lambda self: self.env.company)
    
    # État
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmé'),
        ('active', 'En cours'),
        ('closed', 'Fermé'),
        ('cancelled', 'Annulé')
    ], default='draft', string='État', tracking=True, required=True)
    
    # Relations
    revenue_ids = fields.One2many('activity.revenue', 'activity_id', 'Revenus')
    expense_ids = fields.One2many('activity.expense', 'activity_id', 'Dépenses')
    budget_ids = fields.One2many('activity.budget', 'activity_id', 'Budgets')
    
    # Calculs financiers
    total_revenue = fields.Monetary('Total Revenus', compute='_compute_financials', 
                                   store=True, currency_field='currency_id')
    total_expense = fields.Monetary('Total Dépenses', compute='_compute_financials', 
                                   store=True, currency_field='currency_id')
    net_result = fields.Monetary('Résultat Net', compute='_compute_financials', 
                                store=True, currency_field='currency_id')
    
    # Budget
    total_budget = fields.Monetary('Budget Total', compute='_compute_budget', 
                                  store=True, currency_field='currency_id')
    budget_variance = fields.Monetary('Écart Budget', compute='_compute_budget', 
                                     store=True, currency_field='currency_id')
    budget_usage_percent = fields.Float('% Utilisation Budget', 
                                       compute='_compute_budget', store=True)
    
    # Devise
    currency_id = fields.Many2one('res.currency', 'Devise', 
                                 default=lambda self: self.env.company.currency_id)
    
    # Compteurs
    revenue_count = fields.Integer('Nb Revenus', compute='_compute_counts')
    expense_count = fields.Integer('Nb Dépenses', compute='_compute_counts')
    budget_count = fields.Integer('Nb Budgets', compute='_compute_counts')

    color = fields.Integer('Couleur', default=0)

    @api.depends('name', 'code')
    def _compute_display_name(self):
        for record in self:
            if record.code and record.code != _('New'):
                record.display_name = f"[{record.code}] {record.name}"
            else:
                record.display_name = record.name or ''
    
    @api.depends('revenue_ids.amount', 'expense_ids.amount')
    def _compute_financials(self):
        for record in self:
            record.total_revenue = sum(record.revenue_ids.mapped('amount'))
            record.total_expense = sum(record.expense_ids.mapped('amount'))
            record.net_result = record.total_revenue - record.total_expense
    
    @api.depends('budget_ids.amount', 'total_expense')
    def _compute_budget(self):
        for record in self:
            record.total_budget = sum(record.budget_ids.mapped('amount'))
            record.budget_variance = record.total_budget - record.total_expense
            if record.total_budget > 0:
                record.budget_usage_percent = (record.total_expense / record.total_budget) * 100
            else:
                record.budget_usage_percent = 0.0
    
    @api.depends('revenue_ids', 'expense_ids', 'budget_ids')
    def _compute_counts(self):
        for record in self:
            record.revenue_count = len(record.revenue_ids)
            record.expense_count = len(record.expense_ids)
            record.budget_count = len(record.budget_ids)
    
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.end_date and record.start_date > record.end_date:
                raise ValidationError(_("La date de fin doit être postérieure à la date de début."))
    
    @api.model
    def create(self, vals):
        if vals.get('code', _('New')) == _('New'):
            vals['code'] = self.env['ir.sequence'].next_by_code('activity.financial') or _('New')
        return super().create(vals)
    
    def action_confirm(self):
        """Confirmer l'activité"""
        for record in self:
            if record.state != 'draft':
                raise UserError(_("Seules les activités en brouillon peuvent être confirmées."))
            record.state = 'confirmed'
            record.message_post(body=_("Activité confirmée"))
    
    def action_start(self):
        """Démarrer l'activité"""
        for record in self:
            if record.state != 'confirmed':
                raise UserError(_("Seules les activités confirmées peuvent être démarrées."))
            record.state = 'active'
            record.message_post(body=_("Activité démarrée"))
    
    def action_close(self):
        """Fermer l'activité"""
        for record in self:
            if record.state not in ['confirmed', 'active']:
                raise UserError(_("Cette activité ne peut pas être fermée."))
            record.state = 'closed'
            record.message_post(body=_("Activité fermée"))
    
    def action_cancel(self):
        """Annuler l'activité"""
        for record in self:
            if record.state == 'closed':
                raise UserError(_("Une activité fermée ne peut pas être annulée."))
            record.state = 'cancelled'
            record.message_post(body=_("Activité annulée"))
    
    def action_reset_to_draft(self):
        """Remettre en brouillon"""
        for record in self:
            record.state = 'draft'
            record.message_post(body=_("Activité remise en brouillon"))
    
    # Actions pour ouvrir les vues liées
    def action_view_revenues(self):
        action = self.env.ref('activity_financial.action_revenue').read()[0]
        action['domain'] = [('activity_id', '=', self.id)]
        action['context'] = {'default_activity_id': self.id}
        return action
    
    def action_view_expenses(self):
        action = self.env.ref('activity_financial.action_expense').read()[0]
        action['domain'] = [('activity_id', '=', self.id)]
        action['context'] = {'default_activity_id': self.id}
        return action
    
    def action_view_budgets(self):
        action = self.env.ref('activity_financial.action_budget').read()[0]
        action['domain'] = [('activity_id', '=', self.id)]
        action['context'] = {'default_activity_id': self.id}
        return action

    def _validate_export_data(self, data):
        """Valider les données avant export"""
        
        required_keys = ['kpis', 'charts', 'alerts', 'currency_symbol']
        missing_keys = [key for key in required_keys if key not in data]
        
        if missing_keys:
            raise ValidationError(_("Données incomplètes pour l'export. Clés manquantes: %s") % ', '.join(missing_keys))
        
        # Vérifier les KPIs
        required_kpis = ['total_activities', 'active_activities', 'total_revenue', 'total_expense', 'net_result', 'budget_usage']
        missing_kpis = [kpi for kpi in required_kpis if kpi not in data['kpis']]
        
        if missing_kpis:
            raise ValidationError(_("KPIs manquants: %s") % ', '.join(missing_kpis))
        
        return True

    @api.model
    def generate_export_preview(self, format_type='pdf', period='current_year'):
        """Générer un aperçu de l'export sans créer le fichier"""
        
        try:
            # Récupérer les données
            dashboard_data = self.get_dashboard_data(period)
            
            # Valider les données
            self._validate_export_data(dashboard_data)
            
            # Compter les éléments à exporter
            activities_count = len(self._get_activities_for_period(period))
            charts_count = len([c for c in dashboard_data['charts'].values() if c.get('labels')])
            alerts_count = len(dashboard_data.get('alerts', []))
            
            # Estimer la taille du fichier
            estimated_size = self._estimate_export_size(format_type, dashboard_data, activities_count)
            
            period_labels = {
                'current_month': 'Ce mois',
                'current_quarter': 'Ce trimestre',
                'current_year': 'Cette année',
                'all': 'Toutes les données'
            }
            
            return {
                'format': format_type.upper(),
                'period': period_labels.get(period, period),
                'activities_count': activities_count,
                'charts_count': charts_count,
                'alerts_count': alerts_count,
                'estimated_size': estimated_size,
                'currency': dashboard_data.get('currency_symbol', 'CFA'),
                'generation_time': fields.Datetime.now(),
                'total_revenue': dashboard_data['kpis']['total_revenue'],
                'total_expense': dashboard_data['kpis']['total_expense'],
                'net_result': dashboard_data['kpis']['net_result']
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de la génération de l'aperçu: {e}")
            raise UserError(_("Erreur lors de la génération de l'aperçu: %s") % str(e))

    def _create_pdf_header_footer(self, canvas, doc):
        """Créer l'en-tête et le pied de page pour le PDF"""
        
        # En-tête
        canvas.saveState()
        canvas.setFont('Helvetica-Bold', 10)
        canvas.setFillColor(colors.HexColor('#6c757d'))
        canvas.drawString(2*cm, A4[1] - 1.5*cm, self.env.company.name or "Entreprise")
        canvas.drawRightString(A4[0] - 2*cm, A4[1] - 1.5*cm, f"Page {doc.page}")
        
        # Ligne de séparation
        canvas.setStrokeColor(colors.HexColor('#dee2e6'))
        canvas.line(2*cm, A4[1] - 1.8*cm, A4[0] - 2*cm, A4[1] - 1.8*cm)
        
        # Pied de page
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#6c757d'))
        canvas.drawString(2*cm, 1*cm, f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}")
        canvas.drawRightString(A4[0] - 2*cm, 1*cm, "Système de Gestion d'Activités Financières")
        
        # Ligne de séparation du pied
        canvas.line(2*cm, 1.3*cm, A4[0] - 2*cm, 1.3*cm)
        
        canvas.restoreState()

    @api.model
    def export_dashboard_csv(self, period='current_year'):
        """Exporter les données au format CSV simple"""
        
        try:
            import csv
            
            # Récupérer les données
            activities = self._get_activities_for_period(period)
            
            # Créer le fichier CSV
            output = io.StringIO()
            writer = csv.writer(output, delimiter=';', quotechar='"')
            
            # En-têtes
            writer.writerow([
                'Code Activité',
                'Nom Activité', 
                'État',
                'Date Début',
                'Date Fin',
                'Responsable',
                'Total Revenus',
                'Total Dépenses',
                'Résultat Net',
                'Budget Total',
                'Écart Budget',
                '% Utilisation Budget'
            ])
            
            # Données
            for activity in activities:
                writer.writerow([
                    activity.code or '',
                    activity.name or '',
                    dict(activity._fields['state'].selection).get(activity.state, ''),
                    activity.start_date.strftime('%d/%m/%Y') if activity.start_date else '',
                    activity.end_date.strftime('%d/%m/%Y') if activity.end_date else '',
                    activity.responsible_id.name or '',
                    f"{activity.total_revenue:.2f}".replace('.', ','),
                    f"{activity.total_expense:.2f}".replace('.', ','),
                    f"{activity.net_result:.2f}".replace('.', ','),
                    f"{activity.total_budget:.2f}".replace('.', ','),
                    f"{activity.budget_variance:.2f}".replace('.', ','),
                    f"{activity.budget_usage_percent:.1f}".replace('.', ',')
                ])
            
            csv_data = output.getvalue().encode('utf-8-sig')  # BOM pour Excel
            output.close()
            
            # Créer l'attachement
            filename = f"dashboard_activites_{period}_{fields.Date.today().strftime('%Y%m%d')}.csv"
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(csv_data),
                'res_model': self._name,
                'mimetype': 'text/csv',
            })
            
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'new',
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de l'export CSV: {e}")
            raise UserError(_("Erreur lors de la génération du fichier CSV: %s") % str(e))

    @api.model
    def export_dashboard_pdf(self, period='current_year'):
        """Exporter le dashboard au format PDF"""
        
        if not REPORTLAB_AVAILABLE:
            raise UserError(_("La bibliothèque ReportLab n'est pas installée. "
                            "Veuillez l'installer avec: pip install reportlab"))
        
        try:
            # Récupérer les données du dashboard
            dashboard_data = self.get_dashboard_data(period)
            
            # Créer un fichier temporaire
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                pdf_file = tmp_file.name
            
            # Générer le PDF
            self._generate_pdf_report(pdf_file, dashboard_data, period)
            
            # Lire le fichier généré
            with open(pdf_file, 'rb') as f:
                pdf_data = f.read()
            
            # Nettoyer le fichier temporaire
            os.unlink(pdf_file)
            
            # Créer l'attachement
            filename = f"dashboard_activites_{period}_{fields.Date.today().strftime('%Y%m%d')}.pdf"
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(pdf_data),
                'res_model': self._name,
                'mimetype': 'application/pdf',
            })
            
            # Retourner l'action de téléchargement
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'new',
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de l'export PDF: {e}")
            raise UserError(_("Erreur lors de la génération du PDF: %s") % str(e))

    @api.model
    def export_dashboard(self, format_type='json', period='current_year'):
        """Méthode unifiée d'export du dashboard"""
        
        # Vérifier le format demandé
        if format_type == 'pdf':
            return self.export_dashboard_pdf(period)
        elif format_type == 'excel':
            return self.export_dashboard_excel(period)
        elif format_type == 'json':
            return self.export_dashboard_json(period)
        else:
            raise UserError(_("Format d'export non supporté: %s") % format_type)

    @api.model
    def _generate_dashboard_backup(self, period='current_year'):
        """Générer une sauvegarde complète des données du dashboard"""
        
        try:
            # Récupérer toutes les données
            dashboard_data = self.get_dashboard_data(period)
            activities = self._get_activities_for_period(period)
            
            # Préparer les données complètes
            backup_data = {
                'export_info': {
                    'period': period,
                    'export_date': fields.Datetime.now().isoformat(),
                    'user': self.env.user.name,
                    'company': self.env.company.name,
                },
                'dashboard_summary': dashboard_data,
                'activities_detail': []
            }
            
            # Ajouter les détails des activités
            for activity in activities:
                activity_detail = {
                    'id': activity.id,
                    'code': activity.code,
                    'name': activity.name,
                    'state': activity.state,
                    'start_date': activity.start_date.isoformat() if activity.start_date else None,
                    'end_date': activity.end_date.isoformat() if activity.end_date else None,
                    'responsible': activity.responsible_id.name if activity.responsible_id else None,
                    'financials': {
                        'total_revenue': activity.total_revenue,
                        'total_expense': activity.total_expense,
                        'net_result': activity.net_result,
                        'total_budget': activity.total_budget,
                        'budget_variance': activity.budget_variance,
                        'budget_usage_percent': activity.budget_usage_percent
                    },
                    'revenues': [],
                    'expenses': [],
                    'budgets': []
                }
                
                # Détail des revenus
                for revenue in activity.revenue_ids:
                    activity_detail['revenues'].append({
                        'name': revenue.name,
                        'amount': revenue.amount,
                        'date': revenue.date.isoformat() if revenue.date else None,
                        'source': revenue.source_id.name if hasattr(revenue, 'source_id') and revenue.source_id else None
                    })
                
                # Détail des dépenses
                for expense in activity.expense_ids:
                    activity_detail['expenses'].append({
                        'name': expense.name,
                        'amount': expense.amount,
                        'date': expense.date.isoformat() if expense.date else None,
                        'category': expense.category_id.name if expense.category_id else None,
                        'state': expense.state,
                        'user': expense.user_id.name if hasattr(expense, 'user_id') and expense.user_id else None
                    })
                
                # Détail des budgets
                for budget in activity.budget_ids:
                    activity_detail['budgets'].append({
                        'name': budget.name if hasattr(budget, 'name') else f"Budget {budget.id}",
                        'amount': budget.amount,
                        'spent_amount': budget.spent_amount if hasattr(budget, 'spent_amount') else 0,
                        'category': budget.category_id.name if budget.category_id else None
                    })
                
                backup_data['activities_detail'].append(activity_detail)
            
            return backup_data
            
        except Exception as e:
            _logger.error(f"Erreur lors de la génération de la sauvegarde: {e}")
            raise UserError(_("Erreur lors de la génération de la sauvegarde: %s") % str(e))

    def _estimate_export_size(self, format_type, data, activities_count):
        """Estimer la taille du fichier d'export"""
        
        # Estimations approximatives en KB
        base_sizes = {
            'pdf': 50,  # PDF de base
            'excel': 30,  # Excel de base
            'json': 5,  # JSON de base
            'csv': 2   # CSV de base
        }
        
        # Facteurs de multiplication selon le contenu
        size_per_activity = {
            'pdf': 2,
            'excel': 1.5,
            'json': 1,
            'csv': 0.5
        }
        
        base_size = base_sizes.get(format_type, 20)
        activity_factor = size_per_activity.get(format_type, 1)
        charts_count = len([c for c in data.get('charts', {}).values() if c.get('labels')])
        
        estimated_kb = base_size + (activities_count * activity_factor) + (charts_count * 10)
        
        if estimated_kb < 1024:
            return f"{estimated_kb:.0f} KB"
        else:
            return f"{estimated_kb/1024:.1f} MB"

    def _enhance_excel_with_charts(self, workbook, ws_name, chart_data, chart_type, title):
        """Ajouter des graphiques Excel avancés"""
        
        try:
            worksheet = workbook.get_worksheet_by_name(ws_name)
            if not worksheet:
                return
            
            # Configuration selon le type de graphique
            chart_config = {'type': chart_type}
            
            if chart_type == 'pie':
                chart_config.update({
                    'subtype': 'pie'
                })
            elif chart_type == 'line':
                chart_config.update({
                    'subtype': 'straight_with_markers'
                })
            elif chart_type == 'column':
                chart_config.update({
                    'subtype': 'stacked'
                })
            
            chart = workbook.add_chart(chart_config)
            
            # Personnalisation du graphique
            chart.set_title({
                'name': title,
                'name_font': {'size': 14, 'bold': True}
            })
            
            chart.set_chartarea({
                'border': {'color': '#E0E0E0'},
                'fill': {'color': '#FAFAFA'}
            })
            
            chart.set_plotarea({
                'border': {'color': '#E0E0E0'},
                'fill': {'color': '#FFFFFF'}
            })
            
            # Légende
            chart.set_legend({
                'position': 'bottom',
                'font': {'size': 10}
            })
            
            return chart
            
        except Exception as e:
            _logger.warning(f"Impossible de créer le graphique Excel: {e}")
            return None

    @api.model
    def get_export_formats(self):
        """Retourner les formats d'export disponibles"""
        
        formats = [
            {
                'key': 'json',
                'name': 'JSON (Données brutes)',
                'icon': 'fa-code',
                'available': True,
                'description': 'Données complètes au format JSON'
            }
        ]
        
        if REPORTLAB_AVAILABLE:
            formats.append({
                'key': 'pdf',
                'name': 'PDF (Rapport)',
                'icon': 'fa-file-pdf-o',
                'available': True,
                'description': 'Rapport formaté avec graphiques et analyses'
            })
        else:
            formats.append({
                'key': 'pdf',
                'name': 'PDF (Non disponible)',
                'icon': 'fa-file-pdf-o',
                'available': False,
                'description': 'Installer reportlab: pip install reportlab'
            })
        
        if XLSXWRITER_AVAILABLE:
            formats.append({
                'key': 'excel',
                'name': 'Excel (Données)',
                'icon': 'fa-file-excel-o',
                'available': True,
                'description': 'Données détaillées avec graphiques Excel'
            })
        else:
            formats.append({
                'key': 'excel',
                'name': 'Excel (Non disponible)',
                'icon': 'fa-file-excel-o',
                'available': False,
                'description': 'Installer xlsxwriter: pip install xlsxwriter'
            })
        
        return formats

    @api.model
    def export_dashboard_json(self, period='current_year'):
        """Exporter les données du dashboard au format JSON"""
        
        try:
            import json
            
            # Générer la sauvegarde complète
            backup_data = self._generate_dashboard_backup(period)
            
            # Convertir en JSON
            json_data = json.dumps(backup_data, indent=2, ensure_ascii=False, default=str)
            
            # Créer l'attachement
            filename = f"dashboard_backup_{period}_{fields.Date.today().strftime('%Y%m%d')}.json"
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(json_data.encode('utf-8')),
                'res_model': self._name,
                'mimetype': 'application/json',
            })
            
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'new',
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de l'export JSON: {e}")
            raise UserError(_("Erreur lors de la génération du fichier JSON: %s") % str(e))

    @api.model
    def export_dashboard_excel(self, period='current_year'):
        """Exporter le dashboard au format Excel"""
        
        if not XLSXWRITER_AVAILABLE:
            raise UserError(_("La bibliothèque XlsxWriter n'est pas installée. "
                            "Veuillez l'installer avec: pip install xlsxwriter"))
        
        try:
            # Récupérer les données
            dashboard_data = self.get_dashboard_data(period)
            
            # Créer un fichier temporaire
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
                excel_file = tmp_file.name
            
            # Générer l'Excel
            self._generate_excel_report(excel_file, dashboard_data, period)
            
            # Lire le fichier généré
            with open(excel_file, 'rb') as f:
                excel_data = f.read()
            
            # Nettoyer le fichier temporaire
            os.unlink(excel_file)
            
            # Créer l'attachement
            filename = f"dashboard_activites_{period}_{fields.Date.today().strftime('%Y%m%d')}.xlsx"
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(excel_data),
                'res_model': self._name,
                'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            })
            
            # Retourner l'action de téléchargement
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'new',
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de l'export Excel: {e}")
            raise UserError(_("Erreur lors de la génération du fichier Excel: %s") % str(e))

    def _add_pdf_chart_placeholder(self, story, chart_title, chart_data):
        """Ajouter un placeholder pour les graphiques dans le PDF"""
        
        story.append(Paragraph(f"<b>{chart_title}</b>", ParagraphStyle(
            'ChartTitle',
            fontSize=12,
            textColor=colors.HexColor('#495057'),
            spaceAfter=10
        )))
        
        # Analyser les données du graphique
        if chart_data.get('labels') and chart_data.get('datasets'):
            labels = chart_data['labels']
            datasets = chart_data['datasets']
            
            if chart_data.get('type') == 'doughnut' and len(datasets) > 0:
                # Pour les graphiques en secteurs, créer un tableau
                data_table = [['Catégorie', 'Valeur', 'Pourcentage']]
                total = sum(datasets[0]['data'])
                
                for i, (label, value) in enumerate(zip(labels, datasets[0]['data'])):
                    percentage = (value / total * 100) if total > 0 else 0
                    data_table.append([
                        label,
                        f"{value:,.0f}",
                        f"{percentage:.1f}%"
                    ])
                
                table = Table(data_table, colWidths=[2*inch, 1.5*inch, 1*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6c757d')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                
                story.append(table)
            
            elif chart_data.get('type') in ['line', 'bar'] and len(datasets) > 0:
                # Pour les graphiques linéaires/barres, créer un tableau de données
                data_table = [['Période'] + [ds['label'] for ds in datasets]]
                
                for i, label in enumerate(labels):
                    row = [label]
                    for dataset in datasets:
                        value = dataset['data'][i] if i < len(dataset['data']) else 0
                        row.append(f"{value:,.0f}")
                    data_table.append(row)
                
                col_widths = [2*inch] + [1.5*inch] * len(datasets)
                table = Table(data_table, colWidths=col_widths)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6c757d')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                
                story.append(table)
        
        story.append(Spacer(1, 15))

    @api.model
    def check_export_dependencies(self):
        """Vérifier la disponibilité des bibliothèques d'export"""
        
        dependencies = {
            'reportlab': REPORTLAB_AVAILABLE,
            'xlsxwriter': XLSXWRITER_AVAILABLE
        }
        
        missing = [lib for lib, available in dependencies.items() if not available]
        
        if missing:
            install_commands = {
                'reportlab': 'pip install reportlab',
                'xlsxwriter': 'pip install xlsxwriter'
            }
            
            message = _("Bibliothèques manquantes pour l'export:\n")
            for lib in missing:
                message += f"- {lib}: {install_commands.get(lib, f'pip install {lib}')}\n"
            
            return {
                'available': False,
                'missing': missing,
                'message': message
            }
        
        return {
            'available': True,
            'missing': [],
            'message': _("Toutes les bibliothèques d'export sont disponibles")
        }

    def _generate_excel_report(self, filename, data, period):
        """Générer le rapport Excel avec xlsxwriter"""
        
        workbook = xlsxwriter.Workbook(filename)
        
        # Définir les formats
        title_format = workbook.add_format({
            'font_size': 18,
            'bold': True,
            'font_color': '#0d6efd',
            'align': 'center',
            'valign': 'vcenter'
        })
        
        header_format = workbook.add_format({
            'font_size': 12,
            'bold': True,
            'bg_color': '#e9ecef',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        
        currency_format = workbook.add_format({
            'num_format': '#,##0 "CFA"',
            'border': 1,
            'align': 'right'
        })
        
        percentage_format = workbook.add_format({
            'num_format': '0.0"%"',
            'border': 1,
            'align': 'right'
        })
        
        number_format = workbook.add_format({
            'num_format': '#,##0',
            'border': 1,
            'align': 'right'
        })
        
        text_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter'
        })
        
        # Feuille 1: Résumé Exécutif
        ws_summary = workbook.add_worksheet('Résumé Exécutif')
        ws_summary.set_column('A:A', 20)
        ws_summary.set_column('B:B', 15)
        ws_summary.set_column('C:C', 30)
        
        # En-tête
        ws_summary.merge_range('A1:C1', 'Tableau de Bord Activités Financières', title_format)
        ws_summary.merge_range('A2:C2', f'Période: {period} - {fields.Date.today().strftime("%d/%m/%Y")}', header_format)
        
        # KPIs
        row = 4
        ws_summary.write(row, 0, 'INDICATEURS CLÉS', header_format)
        ws_summary.write(row, 1, 'VALEUR', header_format)
        ws_summary.write(row, 2, 'DESCRIPTION', header_format)
        
        kpis_info = [
            ('Total Activités', data['kpis']['total_activities'], 'Nombre total d\'activités', number_format),
            ('Activités Actives', data['kpis']['active_activities'], 'Activités en cours d\'exécution', number_format),
            ('Total Revenus', data['kpis']['total_revenue'], 'Revenus cumulés de la période', currency_format),
            ('Total Dépenses', data['kpis']['total_expense'], 'Dépenses approuvées de la période', currency_format),
            ('Résultat Net', data['kpis']['net_result'], 'Différence revenus - dépenses', currency_format),
            ('Utilisation Budget', data['kpis']['budget_usage']/100, 'Pourcentage du budget utilisé', percentage_format)
        ]
        
        for i, (label, value, desc, fmt) in enumerate(kpis_info, start=row+1):
            ws_summary.write(i, 0, label, text_format)
            ws_summary.write(i, 1, value, fmt)
            ws_summary.write(i, 2, desc, text_format)
        
        # Feuille 2: Détail des Revenus
        if data.get('charts', {}).get('revenue_trend', {}).get('labels'):
            ws_revenue = workbook.add_worksheet('Détail Revenus')
            ws_revenue.set_column('A:A', 15)
            ws_revenue.set_column('B:B', 15)
            
            ws_revenue.merge_range('A1:B1', 'Évolution des Revenus', title_format)
            
            revenue_chart = data['charts']['revenue_trend']
            if revenue_chart.get('labels') and revenue_chart.get('datasets'):
                ws_revenue.write(2, 0, 'Période', header_format)
                ws_revenue.write(2, 1, 'Revenus', header_format)
                
                for i, (label, amount) in enumerate(zip(revenue_chart['labels'], revenue_chart['datasets'][0]['data']), start=3):
                    ws_revenue.write(i, 0, label, text_format)
                    ws_revenue.write(i, 1, amount, currency_format)
                
                # Ajouter un graphique Excel
                chart = workbook.add_chart({'type': 'line'})
                chart.add_series({
                    'name': 'Revenus',
                    'categories': f'=\'Détail Revenus\'!A4:A{3+len(revenue_chart["labels"])}',
                    'values': f'=\'Détail Revenus\'!B4:B{3+len(revenue_chart["labels"])}',
                    'line': {'color': '#36A2EB'}
                })
                chart.set_title({'name': 'Évolution des Revenus'})
                chart.set_x_axis({'name': 'Période'})
                chart.set_y_axis({'name': 'Montant'})
                ws_revenue.insert_chart('D2', chart)
        
        # Feuille 3: Analyse des Dépenses
        if data.get('charts', {}).get('expense_by_category', {}).get('labels'):
            ws_expenses = workbook.add_worksheet('Analyse Dépenses')
            ws_expenses.set_column('A:A', 20)
            ws_expenses.set_column('B:B', 15)
            ws_expenses.set_column('C:C', 12)
            
            ws_expenses.merge_range('A1:C1', 'Dépenses par Catégorie', title_format)
            
            expense_chart = data['charts']['expense_by_category']
            if expense_chart.get('labels') and expense_chart.get('datasets'):
                ws_expenses.write(2, 0, 'Catégorie', header_format)
                ws_expenses.write(2, 1, 'Montant', header_format)
                ws_expenses.write(2, 2, 'Pourcentage', header_format)
                
                total_expenses = sum(expense_chart['datasets'][0]['data'])
                
                for i, (label, amount) in enumerate(zip(expense_chart['labels'], expense_chart['datasets'][0]['data']), start=3):
                    percentage = (amount / total_expenses) if total_expenses > 0 else 0
                    ws_expenses.write(i, 0, label, text_format)
                    ws_expenses.write(i, 1, amount, currency_format)
                    ws_expenses.write(i, 2, percentage, percentage_format)
                
                # Graphique en secteurs
                chart = workbook.add_chart({'type': 'pie'})
                chart.add_series({
                    'name': 'Dépenses par catégorie',
                    'categories': f'=\'Analyse Dépenses\'!A4:A{3+len(expense_chart["labels"])}',
                    'values': f'=\'Analyse Dépenses\'!B4:B{3+len(expense_chart["labels"])}',
                })
                chart.set_title({'name': 'Répartition des Dépenses'})
                ws_expenses.insert_chart('E2', chart)
        
        # Feuille 4: Analyse Budgétaire
        if data.get('charts', {}).get('budget_analysis', {}).get('labels'):
            ws_budget = workbook.add_worksheet('Analyse Budget')
            ws_budget.set_column('A:A', 20)
            ws_budget.set_column('B:B', 15)
            ws_budget.set_column('C:C', 15)
            ws_budget.set_column('D:D', 12)
            
            ws_budget.merge_range('A1:D1', 'Analyse Budgétaire', title_format)
            
            budget_chart = data['charts']['budget_analysis']
            if budget_chart.get('labels') and len(budget_chart.get('datasets', [])) >= 2:
                ws_budget.write(2, 0, 'Catégorie', header_format)
                ws_budget.write(2, 1, 'Budget', header_format)
                ws_budget.write(2, 2, 'Dépensé', header_format)
                ws_budget.write(2, 3, 'Écart %', header_format)
                
                budget_data = budget_chart['datasets'][0]['data']
                spent_data = budget_chart['datasets'][1]['data']
                
                for i, (label, budget, spent) in enumerate(zip(budget_chart['labels'], budget_data, spent_data), start=3):
                    variance = ((spent / budget) - 1) if budget > 0 else 0
                    ws_budget.write(i, 0, label, text_format)
                    ws_budget.write(i, 1, budget, currency_format)
                    ws_budget.write(i, 2, spent, currency_format)
                    ws_budget.write(i, 3, variance, percentage_format)
                
                # Graphique en barres
                chart = workbook.add_chart({'type': 'column'})
                chart.add_series({
                    'name': 'Budget',
                    'categories': f'=\'Analyse Budget\'!A4:A{3+len(budget_chart["labels"])}',
                    'values': f'=\'Analyse Budget\'!B4:B{3+len(budget_chart["labels"])}',
                    'fill': {'color': '#36A2EB'}
                })
                chart.add_series({
                    'name': 'Dépensé',
                    'categories': f'=\'Analyse Budget\'!A4:A{3+len(budget_chart["labels"])}',
                    'values': f'=\'Analyse Budget\'!C4:C{3+len(budget_chart["labels"])}',
                    'fill': {'color': '#FF6384'}
                })
                chart.set_title({'name': 'Budget vs Réalisé'})
                chart.set_x_axis({'name': 'Catégories'})
                chart.set_y_axis({'name': 'Montant'})
                ws_budget.insert_chart('F2', chart)
        
        # Feuille 5: Données Brutes
        ws_raw = workbook.add_worksheet('Données Brutes')
        ws_raw.set_column('A:A', 15)
        ws_raw.set_column('B:B', 20)
        ws_raw.set_column('C:C', 15)
        ws_raw.set_column('D:D', 15)
        ws_raw.set_column('E:E', 15)
        ws_raw.set_column('F:F', 12)
        
        ws_raw.merge_range('A1:F1', 'Données Détaillées des Activités', title_format)
        
        # En-têtes
        headers = ['Code', 'Nom', 'Revenus', 'Dépenses', 'Résultat', 'État']
        for col, header in enumerate(headers):
            ws_raw.write(2, col, header, header_format)
        
        # Récupérer les activités détaillées
        activities = self._get_activities_for_period(period)
        
        for row, activity in enumerate(activities, start=3):
            ws_raw.write(row, 0, activity.code or '', text_format)
            ws_raw.write(row, 1, activity.name or '', text_format)
            ws_raw.write(row, 2, activity.total_revenue, currency_format)
            ws_raw.write(row, 3, activity.total_expense, currency_format)
            ws_raw.write(row, 4, activity.net_result, currency_format)
            ws_raw.write(row, 5, dict(activity._fields['state'].selection).get(activity.state, ''), text_format)
        
        # Feuille 6: Métadonnées
        ws_meta = workbook.add_worksheet('Métadonnées')
        ws_meta.set_column('A:A', 20)
        ws_meta.set_column('B:B', 30)
        
        ws_meta.merge_range('A1:B1', 'Informations sur le Rapport', title_format)
        
        metadata = [
            ['Période', period],
            ['Date de génération', datetime.now().strftime('%d/%m/%Y %H:%M')],
            ['Utilisateur', self.env.user.name],
            ['Entreprise', self.env.company.name],
            ['Devise', data.get('currency_symbol', 'CFA')],
            ['Nombre d\'activités', str(data['kpis']['total_activities'])],
            ['Version du module', '1.0'],
            ['Dernière mise à jour', data.get('last_update', '')]
        ]
        
        for i, (key, value) in enumerate(metadata, start=3):
            ws_meta.write(i, 0, key, header_format)
            ws_meta.write(i, 1, value, text_format)
        
        workbook.close()

    def _get_activities_for_period(self, period):
        """Récupérer les activités pour une période donnée"""
        
        today = fields.Date.today()
        domain = []
        
        if period == 'current_month':
            start_date = today.replace(day=1)
            end_date = (start_date + relativedelta(months=1)) - timedelta(days=1)
        elif period == 'current_quarter':
            quarter = (today.month - 1) // 3 + 1
            start_date = today.replace(month=(quarter-1)*3+1, day=1)
            end_date = (start_date + relativedelta(months=3)) - timedelta(days=1)
        elif period == 'current_year':
            start_date = today.replace(month=1, day=1)
            end_date = today.replace(month=12, day=31)
        
        if start_date and end_date:
            domain = [
                '|',
                ('start_date', '>=', start_date),
                ('end_date', '<=', end_date)
            ]
        
        return self.search(domain, order='total_revenue desc')

    def _generate_pdf_report(self, filename, data, period):
        """Générer le rapport PDF avec ReportLab"""
        
        # Configuration du document
        doc = SimpleDocTemplate(
            filename,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#0d6efd'),
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#6c757d'),
            alignment=TA_CENTER,
            spaceAfter=20
        )
        
        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#495057'),
            spaceAfter=12,
            spaceBefore=20
        )
        
        # Contenu du PDF
        story = []
        
        # En-tête
        company_name = self.env.company.name or "Votre Entreprise"
        story.append(Paragraph(f"Tableau de Bord Financier", title_style))
        story.append(Paragraph(f"{company_name}", subtitle_style))
        
        # Période et date
        period_labels = {
            'current_month': 'Ce mois',
            'current_quarter': 'Ce trimestre', 
            'current_year': 'Cette année',
            'all': 'Toutes les données'
        }
        period_label = period_labels.get(period, period)
        
        story.append(Paragraph(f"Période: {period_label}", styles['Normal']))
        story.append(Paragraph(f"Généré le: {fields.Date.today().strftime('%d/%m/%Y')}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Section KPIs
        story.append(Paragraph("Indicateurs Clés de Performance", section_style))
        
        kpis_data = [
            ['Indicateur', 'Valeur'],
            ['Total Activités', str(data['kpis']['total_activities'])],
            ['Activités Actives', str(data['kpis']['active_activities'])],
            ['Total Revenus', f"{data['kpis']['total_revenue']:,.0f} {data['currency_symbol']}"],
            ['Total Dépenses', f"{data['kpis']['total_expense']:,.0f} {data['currency_symbol']}"],
            ['Résultat Net', f"{data['kpis']['net_result']:,.0f} {data['currency_symbol']}"],
            ['Utilisation Budget', f"{data['kpis']['budget_usage']:.1f}%"]
        ]
        
        kpis_table = Table(kpis_data, colWidths=[4*inch, 2*inch])
        kpis_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        story.append(kpis_table)
        story.append(Spacer(1, 20))
        
        # Section Alertes
        if data.get('alerts'):
            story.append(Paragraph("Alertes", section_style))
            
            alerts_data = [['Type', 'Titre', 'Message']]
            for alert in data['alerts']:
                alert_type = {
                    'danger': 'Critique',
                    'warning': 'Attention',
                    'info': 'Information',
                    'success': 'Succès'
                }.get(alert['type'], alert['type'])
                
                alerts_data.append([
                    alert_type,
                    alert['title'],
                    alert['message']
                ])
            
            alerts_table = Table(alerts_data, colWidths=[1.5*inch, 2.5*inch, 3*inch])
            alerts_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dc3545')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            story.append(alerts_table)
            story.append(Spacer(1, 20))
        
        # Section Analyse détaillée
        story.append(Paragraph("Analyse Détaillée", section_style))
        
        analysis_text = f"""
        <b>Résumé de la période {period_label}:</b><br/>
        <br/>
        • Nombre total d'activités: {data['kpis']['total_activities']}<br/>
        • Activités en cours: {data['kpis']['active_activities']}<br/>
        • Rentabilité: {(data['kpis']['net_result'] / data['kpis']['total_revenue'] * 100) if data['kpis']['total_revenue'] > 0 else 0:.1f}%<br/>
        • Taux d'utilisation du budget: {data['kpis']['budget_usage']:.1f}%<br/>
        <br/>
        <b>Recommandations:</b><br/>
        """
        
        # Ajout de recommandations automatiques
        recommendations = []
        if data['kpis']['budget_usage'] > 100:
            recommendations.append("• Réviser les budgets - dépassement constaté")
        elif data['kpis']['budget_usage'] > 80:
            recommendations.append("• Surveiller les dépenses - budget proche de la limite")
        
        if data['kpis']['net_result'] < 0:
            recommendations.append("• Analyser les coûts - résultat négatif")
        elif data['kpis']['net_result'] > 0:
            recommendations.append("• Performance positive - maintenir la trajectoire")
        
        if not recommendations:
            recommendations.append("• Situation financière stable")
        
        analysis_text += "<br/>".join(recommendations)
        
        story.append(Paragraph(analysis_text, styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Graphiques (descriptions textuelles)
        if data.get('charts', {}).get('expense_by_category', {}).get('labels'):
            story.append(Paragraph("Répartition des Dépenses", section_style))
            
            expense_chart = data['charts']['expense_by_category']
            if expense_chart.get('labels') and expense_chart.get('datasets'):
                expense_data = [['Catégorie', 'Montant', 'Pourcentage']]
                total_expenses = sum(expense_chart['datasets'][0]['data'])
                
                for i, (label, amount) in enumerate(zip(expense_chart['labels'], expense_chart['datasets'][0]['data'])):
                    percentage = (amount / total_expenses * 100) if total_expenses > 0 else 0
                    expense_data.append([
                        label,
                        f"{amount:,.0f} {data['currency_symbol']}",
                        f"{percentage:.1f}%"
                    ])
                
                expense_table = Table(expense_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
                expense_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0dcaf0')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
                    ('ALIGN', (1, 1), (-1, -1), 'RIGHT')
                ]))
                
                story.append(expense_table)
        
        # Pied de page avec informations système
        story.append(Spacer(1, 30))
        story.append(Paragraph("_______________", styles['Normal']))
        story.append(Paragraph(
            f"Rapport généré automatiquement par le système de gestion d'activités financières - {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            styles['Italic']
        ))
        
        # Construire le PDF
        doc.build(story)

    @api.model
    def get_dashboard_data(self, period='current_year'):
        """Récupère les données pour le tableau de bord"""
        
        try:
            # Définir les dates selon la période
            today = fields.Date.today()
            start_date = None
            end_date = None
            
            if period == 'current_month':
                start_date = today.replace(day=1)
                end_date = (start_date + relativedelta(months=1)) - timedelta(days=1)
            elif period == 'current_quarter':
                quarter = (today.month - 1) // 3 + 1
                start_date = today.replace(month=(quarter-1)*3+1, day=1)
                end_date = (start_date + relativedelta(months=3)) - timedelta(days=1)
            elif period == 'current_year':
                start_date = today.replace(month=1, day=1)
                end_date = today.replace(month=12, day=31)
            # Pour 'all', start_date et end_date restent None

            # Domaine de base pour filtrer par date
            date_domain = []
            if start_date and end_date:
                date_domain = [
                    '|',
                    ('start_date', '>=', start_date),
                    ('end_date', '<=', end_date)
                ]

            # Récupérer les activités pour la période
            activities = self.search(date_domain)
            
            # Calculer les KPIs
            kpis = self._compute_dashboard_kpis(activities, start_date, end_date)
            
            # Préparer les données des graphiques
            charts = self._prepare_dashboard_charts(activities, start_date, end_date)
            
            # Générer les alertes
            alerts = self._get_dashboard_alerts(activities)
            
            # Obtenir le symbole de devise
            currency = self.env.company.currency_id
            currency_symbol = currency.symbol if currency else "CFA"

            return {
                'kpis': kpis,
                'charts': charts,
                'alerts': alerts,
                'activities_count': len(activities),
                'currency_symbol': currency_symbol,
                'period': period,
                'last_update': fields.Datetime.now().strftime('%d/%m/%Y %H:%M')
            }
            
        except Exception as e:
            _logger.error(f"Erreur dans get_dashboard_data: {e}")
            # Retourner des données par défaut en cas d'erreur
            return {
                'kpis': {
                    'total_activities': 0,
                    'active_activities': 0,
                    'total_revenue': 0,
                    'total_expense': 0,
                    'net_result': 0,
                    'budget_usage': 0
                },
                'charts': {
                    'revenue_trend': {'type': 'line', 'labels': [], 'datasets': []},
                    'expense_by_category': {'type': 'doughnut', 'labels': [], 'datasets': []},
                    'budget_analysis': {'type': 'bar', 'labels': [], 'datasets': []},
                    'top_activities': {'type': 'horizontalBar', 'labels': [], 'datasets': []},
                    'monthly_comparison': {'type': 'line', 'labels': [], 'datasets': []}
                },
                'alerts': [],
                'activities_count': 0,
                'currency_symbol': "CFA",
                'error': str(e)
            }

    def _compute_dashboard_kpis(self, activities, start_date=None, end_date=None):
        """Calcule les KPIs pour le dashboard"""
        
        # Domaine de date pour les revenus/dépenses
        expense_domain = [('activity_id', 'in', activities.ids)]
        revenue_domain = [('activity_id', 'in', activities.ids)]
        
        if start_date and end_date:
            expense_domain.extend([('date', '>=', start_date), ('date', '<=', end_date)])
            revenue_domain.extend([('date', '>=', start_date), ('date', '<=', end_date)])

        # Calculer les totaux avec gestion d'erreurs
        try:
            expenses = self.env['activity.expense'].search(expense_domain + [('state', '=', 'approved')])
            revenues = self.env['activity.revenue'].search(revenue_domain)
            budgets = self.env['activity.budget'].search([('activity_id', 'in', activities.ids)])

            total_expense = sum(expenses.mapped('amount')) if expenses else 0
            total_revenue = sum(revenues.mapped('amount')) if revenues else 0
            total_budget = sum(budgets.mapped('amount')) if budgets else 0
            total_spent = sum(budgets.mapped('spent_amount')) if budgets else 0

            budget_usage = (total_spent / total_budget * 100) if total_budget > 0 else 0

            return {
                'total_activities': len(activities),
                'active_activities': len(activities.filtered(lambda a: a.state == 'active')),
                'total_revenue': total_revenue,
                'total_expense': total_expense,
                'net_result': total_revenue - total_expense,
                'budget_usage': min(budget_usage, 999.9),  # Limiter à 999.9%
                'total_budget': total_budget
            }
        except Exception as e:
            _logger.error(f"Erreur dans _compute_dashboard_kpis: {e}")
            return {
                'total_activities': 0,
                'active_activities': 0,
                'total_revenue': 0,
                'total_expense': 0,
                'net_result': 0,
                'budget_usage': 0,
                'total_budget': 0
            }

    def _prepare_dashboard_charts(self, activities, start_date=None, end_date=None):
        """Prépare les données pour les graphiques"""
        
        try:
            return {
                'revenue_trend': self._get_revenue_trend_data(activities, start_date, end_date),
                'expense_by_category': self._get_expense_by_category_data(activities, start_date, end_date),
                'budget_analysis': self._get_budget_analysis_data(activities),
                'top_activities': self._get_top_activities_data(activities, start_date, end_date),
                'monthly_comparison': self._get_monthly_comparison_data(activities, start_date, end_date)
            }
        except Exception as e:
            _logger.error(f"Erreur dans _prepare_dashboard_charts: {e}")
            return {
                'revenue_trend': {'type': 'line', 'labels': [], 'datasets': []},
                'expense_by_category': {'type': 'doughnut', 'labels': [], 'datasets': []},
                'budget_analysis': {'type': 'bar', 'labels': [], 'datasets': []},
                'top_activities': {'type': 'horizontalBar', 'labels': [], 'datasets': []},
                'monthly_comparison': {'type': 'line', 'labels': [], 'datasets': []}
            }

    def _get_revenue_trend_data(self, activities, start_date, end_date):
        """Données pour le graphique de tendance des revenus"""
        
        try:
            revenues = self.env['activity.revenue'].search([
                ('activity_id', 'in', activities.ids),
                ('date', '>=', start_date if start_date else '2020-01-01'),
                ('date', '<=', end_date if end_date else fields.Date.today())
            ])

            # Grouper par mois
            monthly_data = {}
            for revenue in revenues:
                month_key = revenue.date.strftime('%Y-%m')
                month_label = revenue.date.strftime('%b %Y')
                if month_key not in monthly_data:
                    monthly_data[month_key] = {'label': month_label, 'amount': 0}
                monthly_data[month_key]['amount'] += revenue.amount

            # Trier par date
            sorted_months = sorted(monthly_data.items())
            
            return {
                'type': 'line',
                'labels': [item[1]['label'] for item in sorted_months],
                'datasets': [{
                    'label': 'Revenus',
                    'data': [item[1]['amount'] for item in sorted_months],
                    'borderColor': '#36A2EB',
                    'backgroundColor': 'rgba(54, 162, 235, 0.1)',
                    'tension': 0.4,
                    'fill': True
                }]
            }
        except Exception as e:
            _logger.error(f"Erreur dans _get_revenue_trend_data: {e}")
            return {'type': 'line', 'labels': [], 'datasets': []}

    def _get_expense_by_category_data(self, activities, start_date, end_date):
        """Données pour le graphique des dépenses par catégorie"""
        
        try:
            expenses = self.env['activity.expense'].search([
                ('activity_id', 'in', activities.ids),
                ('state', '=', 'approved'),
                ('date', '>=', start_date if start_date else '2020-01-01'),
                ('date', '<=', end_date if end_date else fields.Date.today())
            ])

            # Grouper par catégorie
            category_data = {}
            for expense in expenses:
                cat_name = expense.category_id.name if expense.category_id else 'Non catégorisé'
                if cat_name not in category_data:
                    category_data[cat_name] = 0
                category_data[cat_name] += expense.amount

            colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']
            
            return {
                'type': 'doughnut',
                'labels': list(category_data.keys()),
                'datasets': [{
                    'data': list(category_data.values()),
                    'backgroundColor': colors[:len(category_data)] if category_data else []
                }]
            }
        except Exception as e:
            _logger.error(f"Erreur dans _get_expense_by_category_data: {e}")
            return {'type': 'doughnut', 'labels': [], 'datasets': []}

    def _get_budget_analysis_data(self, activities):
        """Données pour l'analyse budgétaire"""
        
        try:
            budgets = self.env['activity.budget'].search([
                ('activity_id', 'in', activities.ids)
            ])

            # Grouper par catégorie
            category_data = {}
            for budget in budgets:
                cat_name = budget.category_id.name if budget.category_id else 'Non catégorisé'
                if cat_name not in category_data:
                    category_data[cat_name] = {'budget': 0, 'spent': 0}
                category_data[cat_name]['budget'] += budget.amount
                category_data[cat_name]['spent'] += budget.spent_amount

            return {
                'type': 'bar',
                'labels': list(category_data.keys()),
                'datasets': [{
                    'label': 'Budget',
                    'data': [item['budget'] for item in category_data.values()],
                    'backgroundColor': 'rgba(54, 162, 235, 0.6)',
                    'borderColor': '#36A2EB',
                    'borderWidth': 1
                }, {
                    'label': 'Dépensé',
                    'data': [item['spent'] for item in category_data.values()],
                    'backgroundColor': 'rgba(255, 99, 132, 0.6)',
                    'borderColor': '#FF6384',
                    'borderWidth': 1
                }]
            }
        except Exception as e:
            _logger.error(f"Erreur dans _get_budget_analysis_data: {e}")
            return {'type': 'bar', 'labels': [], 'datasets': []}

    def _get_top_activities_data(self, activities, start_date, end_date):
        """Données pour le top des activités"""
        
        try:
            activity_results = []
            for activity in activities:
                # Filtrer les revenus par date si nécessaire
                revenues_filtered = activity.revenue_ids
                if start_date and end_date:
                    revenues_filtered = revenues_filtered.filtered(
                        lambda r: start_date <= r.date <= end_date
                    )
                
                # Filtrer les dépenses par date si nécessaire
                expenses_filtered = activity.expense_ids.filtered(lambda e: e.state == 'approved')
                if start_date and end_date:
                    expenses_filtered = expenses_filtered.filtered(
                        lambda e: start_date <= e.date <= end_date
                    )
                
                total_revenue = sum(revenues_filtered.mapped('amount'))
                total_expense = sum(expenses_filtered.mapped('amount'))
                net_result = total_revenue - total_expense
                
                activity_results.append((activity.name, net_result))

            # Trier par résultat décroissant et prendre le top 5
            activity_results.sort(key=lambda x: x[1], reverse=True)
            top_5 = activity_results[:5]

            colors = ['#4BC0C0', '#36A2EB', '#FFCE56', '#FF6384', '#9966FF']
            
            return {
                'type': 'horizontalBar',
                'labels': [item[0] for item in top_5],
                'datasets': [{
                    'label': 'Résultat Net',
                    'data': [item[1] for item in top_5],
                    'backgroundColor': colors[:len(top_5)]
                }]
            }
        except Exception as e:
            _logger.error(f"Erreur dans _get_top_activities_data: {e}")
            return {'type': 'horizontalBar', 'labels': [], 'datasets': []}

    def _get_monthly_comparison_data(self, activities, start_date, end_date):
        """Données pour la comparaison mensuelle revenus vs dépenses"""
        
        try:
            revenues = self.env['activity.revenue'].search([
                ('activity_id', 'in', activities.ids),
                ('date', '>=', start_date if start_date else '2020-01-01'),
                ('date', '<=', end_date if end_date else fields.Date.today())
            ])
            
            expenses = self.env['activity.expense'].search([
                ('activity_id', 'in', activities.ids),
                ('state', '=', 'approved'),
                ('date', '>=', start_date if start_date else '2020-01-01'),
                ('date', '<=', end_date if end_date else fields.Date.today())
            ])

            # Grouper par mois
            monthly_revenue = {}
            monthly_expense = {}
            
            for revenue in revenues:
                month_key = revenue.date.strftime('%Y-%m')
                month_label = revenue.date.strftime('%b %Y')
                if month_key not in monthly_revenue:
                    monthly_revenue[month_key] = {'label': month_label, 'amount': 0}
                monthly_revenue[month_key]['amount'] += revenue.amount

            for expense in expenses:
                month_key = expense.date.strftime('%Y-%m')
                month_label = expense.date.strftime('%b %Y')
                if month_key not in monthly_expense:
                    monthly_expense[month_key] = {'label': month_label, 'amount': 0}
                monthly_expense[month_key]['amount'] += expense.amount

            # Créer une liste complète des mois
            all_months = set(monthly_revenue.keys()) | set(monthly_expense.keys())
            sorted_months = sorted(all_months)
            
            labels = []
            revenue_data = []
            expense_data = []
            
            for month_key in sorted_months:
                if month_key in monthly_revenue:
                    labels.append(monthly_revenue[month_key]['label'])
                    revenue_data.append(monthly_revenue[month_key]['amount'])
                else:
                    labels.append(datetime.strptime(month_key, '%Y-%m').strftime('%b %Y'))
                    revenue_data.append(0)
                
                expense_data.append(monthly_expense.get(month_key, {'amount': 0})['amount'])

            return {
                'type': 'line',
                'labels': labels,
                'datasets': [{
                    'label': 'Revenus',
                    'data': revenue_data,
                    'borderColor': '#36A2EB',
                    'backgroundColor': 'rgba(54, 162, 235, 0.1)',
                    'tension': 0.4,
                    'fill': True
                }, {
                    'label': 'Dépenses',
                    'data': expense_data,
                    'borderColor': '#FF6384',
                    'backgroundColor': 'rgba(255, 99, 132, 0.1)',
                    'tension': 0.4,
                    'fill': True
                }]
            }
        except Exception as e:
            _logger.error(f"Erreur dans _get_monthly_comparison_data: {e}")
            return {'type': 'line', 'labels': [], 'datasets': []}

    def _get_dashboard_alerts(self, activities):
        """Génère les alertes pour le dashboard"""
        alerts = []
        
        try:
            # Vérifier les budgets dépassés
            exceeded_budgets = self.env['activity.budget'].search([
                ('activity_id', 'in', activities.ids),
                ('usage_percent', '>', 100)
            ])
            
            if exceeded_budgets:
                alerts.append({
                    'type': 'danger',
                    'title': f'{len(exceeded_budgets)} budget(s) dépassé(s)',
                    'message': 'Des budgets ont dépassé leur allocation',
                    'action': 'activity_financial.action_budget',
                    'count': len(exceeded_budgets)
                })

            # Vérifier les budgets proches du seuil
            warning_budgets = self.env['activity.budget'].search([
                ('activity_id', 'in', activities.ids),
                ('usage_percent', '>=', 80),
                ('usage_percent', '<=', 100)
            ])
            
            if warning_budgets:
                alerts.append({
                    'type': 'warning',
                    'title': f'{len(warning_budgets)} budget(s) en alerte',
                    'message': 'Des budgets approchent de leur limite (>80%)',
                    'action': 'activity_financial.action_budget',
                    'count': len(warning_budgets)
                })

            # Vérifier les dépenses en attente
            pending_expenses = self.env['activity.expense'].search([
                ('activity_id', 'in', activities.ids),
                ('state', '=', 'submitted')
            ])
            
            if pending_expenses:
                alerts.append({
                    'type': 'info',
                    'title': f'{len(pending_expenses)} dépense(s) en attente',
                    'message': 'Des dépenses sont en attente d\'approbation',
                    'action': 'activity_financial.action_expense',
                    'count': len(pending_expenses)
                })

            # Vérifier les activités sans budget
            activities_without_budget = activities.filtered(
                lambda a: not a.budget_ids and a.state == 'active'
            )
            
            if activities_without_budget:
                alerts.append({
                    'type': 'warning',
                    'title': f'{len(activities_without_budget)} activité(s) sans budget',
                    'message': 'Des activités actives n\'ont pas de budget défini',
                    'action': 'activity_financial.action_activity_financial',
                    'count': len(activities_without_budget)
                })

            # Vérifier les activités arrivant à échéance
            soon_ending = activities.filtered(
                lambda a: a.end_date and a.state == 'active' and 
                         (a.end_date - fields.Date.today()).days <= 30
            )
            
            if soon_ending:
                alerts.append({
                    'type': 'info',
                    'title': f'{len(soon_ending)} activité(s) se terminent bientôt',
                    'message': 'Des activités se terminent dans moins de 30 jours',
                    'action': 'activity_financial.action_activity_financial',
                    'count': len(soon_ending)
                })

            return alerts
            
        except Exception as e:
            _logger.error(f"Erreur dans _get_dashboard_alerts: {e}")
            return []