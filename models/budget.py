from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import logging

_logger = logging.getLogger(__name__)

class ActivityBudget(models.Model):
    _name = 'activity.budget'
    _description = 'Budget d\'Activité'
    _order = 'sequence, category_id'
    _inherit = ['mail.thread']

    activity_id = fields.Many2one('activity.financial', 'Activité', 
                                 required=True, ondelete='cascade')
    category_id = fields.Many2one('activity.expense.category', 'Catégorie', required=True)
    sequence = fields.Integer('Séquence', default=10)
    
    # Montants
    amount = fields.Monetary('Montant Budgété', required=True, 
                            currency_field='currency_id', tracking=True)
    spent_amount = fields.Monetary('Montant Dépensé', compute='_compute_spent_amount', 
                                  store=True, currency_field='currency_id')
    committed_amount = fields.Monetary('Montant Engagé', 
                                      currency_field='currency_id',
                                      help="Montant des dépenses soumises mais non approuvées")
    available_amount = fields.Monetary('Montant Disponible', compute='_compute_amounts', 
                                      store=True, currency_field='currency_id')
    
    # Calculs
    variance = fields.Monetary('Écart', compute='_compute_amounts', 
                              store=True, currency_field='currency_id')
    variance_percent = fields.Float('Écart %', compute='_compute_amounts', store=True)
    usage_percent = fields.Float('% Utilisation', compute='_compute_amounts', store=True)
    
    # État du budget
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmé'),
        ('exceeded', 'Dépassé')
    ], default='draft', compute='_compute_state', store=True)
    
    # Alertes
    warning_threshold = fields.Float('Seuil d\'alerte (%)', default=80.0)
    alert_sent = fields.Boolean('Alerte envoyée', default=False)
    
    # Champs liés
    currency_id = fields.Many2one(related='activity_id.currency_id', store=True)
    company_id = fields.Many2one(related='activity_id.company_id', store=True)
    
    # Période
    period_start = fields.Date('Début période')
    period_end = fields.Date('Fin période')
    
    @api.depends('activity_id.expense_ids.amount', 'activity_id.expense_ids.category_id', 
                 'activity_id.expense_ids.state', 'category_id')
    def _compute_spent_amount(self):
        for record in self:
            approved_expenses = record.activity_id.expense_ids.filtered(
                lambda x: x.category_id == record.category_id and x.state == 'approved'
            )
            record.spent_amount = sum(approved_expenses.mapped('amount'))
            
            # Calcul des engagements
            submitted_expenses = record.activity_id.expense_ids.filtered(
                lambda x: x.category_id == record.category_id and x.state == 'submitted'
            )
            record.committed_amount = sum(submitted_expenses.mapped('amount'))
    
    @api.depends('amount', 'spent_amount', 'committed_amount')
    def _compute_amounts(self):
        for record in self:
            record.available_amount = record.amount - record.spent_amount - record.committed_amount
            record.variance = record.amount - record.spent_amount
            
            if record.amount != 0:
                record.variance_percent = (record.variance / record.amount) * 100
                record.usage_percent = (record.spent_amount / record.amount) * 100
            else:
                record.variance_percent = 0.0
                record.usage_percent = 0.0
    
    @api.depends('usage_percent', 'variance')
    def _compute_state(self):
        for record in self:
            if record.variance < 0:
                record.state = 'exceeded'
            elif record.usage_percent > 0:
                record.state = 'confirmed'
            else:
                record.state = 'draft'
    
    @api.constrains('amount')
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError(_("Le montant du budget doit être positif."))
    
    def send_warning_notification(self):
        """Envoie une notification d'alerte de dépassement"""
        for record in self:
            if record.usage_percent >= record.warning_threshold and not record.alert_sent:
                # Créer une activité de suivi
                self.env['mail.activity'].create({
                    'activity_type_id': self.env.ref('mail.mail_activity_data_warning').id,
                    'summary': _('Alerte Budget - %s') % record.category_id.name,
                    'note': _(
                        'Le budget %s de l\'activité %s a atteint %s%% d\'utilisation.<br/>'
                        'Budget: %s<br/>'
                        'Dépensé: %s<br/>'
                        'Disponible: %s'
                    ) % (
                        record.category_id.name,
                        record.activity_id.name,
                        round(record.usage_percent, 2),
                        record.amount,
                        record.spent_amount,
                        record.available_amount
                    ),
                    'res_id': record.activity_id.id,
                    'res_model_id': self.env.ref('activity_financial.model_activity_financial').id,
                    'user_id': record.activity_id.responsible_id.id,
                })
                record.alert_sent = True