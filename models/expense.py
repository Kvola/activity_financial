from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import logging

_logger = logging.getLogger(__name__)

class ActivityExpenseCategory(models.Model):
    _name = 'activity.expense.category'
    _description = 'Catégorie de Dépenses'
    _order = 'sequence, name'

    name = fields.Char('Nom', required=True, translate=True)
    code = fields.Char('Code', required=True)
    sequence = fields.Integer('Séquence', default=10)
    color = fields.Integer('Couleur')
    active = fields.Boolean('Actif', default=True)
    description = fields.Text('Description')
    require_receipt = fields.Boolean('Reçu obligatoire', default=True)

class ActivityExpense(models.Model):
    _name = 'activity.expense'
    _description = 'Dépenses d\'Activité'
    _order = 'date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Description', required=True, tracking=True)
    activity_id = fields.Many2one('activity.financial', 'Activité', 
                                 required=True, ondelete='cascade', tracking=True)
    amount = fields.Monetary('Montant', required=True, currency_field='currency_id', tracking=True)
    date = fields.Date('Date', required=True, default=fields.Date.context_today, tracking=True)
    
    category_id = fields.Many2one('activity.expense.category', 'Catégorie', required=True)
    partner_id = fields.Many2one('res.partner', 'Fournisseur')
    
    # Justificatifs
    attachment_ids = fields.Many2many('ir.attachment', string='Justificatifs')
    receipt_required = fields.Boolean('Reçu obligatoire', default=True)
    receipt_validated = fields.Boolean('Reçu validé', compute='_compute_receipt_validated', store=True)

    # États
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('submitted', 'Soumis'),
        ('approved', 'Approuvé'),
        ('rejected', 'Rejeté')
    ], default='draft', string='État', tracking=True)
    
    # Approbation
    approved_by = fields.Many2one('res.users', 'Approuvé par')
    approved_date = fields.Datetime('Date d\'approbation')
    rejection_reason = fields.Text('Raison du rejet')
    
    # Champs liés
    currency_id = fields.Many2one(related='activity_id.currency_id', store=True)
    company_id = fields.Many2one(related='activity_id.company_id', store=True)
    
    # Suivi
    user_id = fields.Many2one('res.users', 'Saisi par', default=lambda self: self.env.user)
    notes = fields.Html('Notes')
    
    @api.depends('attachment_ids', 'receipt_required')
    def _compute_receipt_validated(self):
        for record in self:
            if not record.receipt_required:
                record.receipt_validated = True
            else:
                record.receipt_validated = bool(record.attachment_ids)
    
    @api.constrains('amount')
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError(_("Le montant de la dépense doit être positif."))
    
    def action_submit(self):
        """Soumettre la dépense pour approbation"""
        for record in self:
            if not record.receipt_validated:
                raise ValidationError(_("Un justificatif est requis pour soumettre cette dépense."))
            record.state = 'submitted'
    
    def action_approve(self):
        """Approuver la dépense"""
        for record in self:
            record.state = 'approved'
            record.approved_by = self.env.user
            record.approved_date = fields.Datetime.now()
    
    def action_reject(self):
        """Rejeter la dépense"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Raison du rejet'),
            'res_model': 'activity.expense.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_expense_id': self.id}
        }