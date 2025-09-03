from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ActivityRevenueCategory(models.Model):
    _name = 'activity.revenue.category'
    _description = 'Catégorie de Revenus'
    _order = 'sequence, name'

    name = fields.Char('Nom', required=True, translate=True)
    code = fields.Char('Code', required=True)
    sequence = fields.Integer('Séquence', default=10)
    color = fields.Integer('Couleur')
    active = fields.Boolean('Actif', default=True)
    description = fields.Text('Description')

class ActivityRevenue(models.Model):
    _name = 'activity.revenue'
    _description = 'Revenus d\'Activité'
    _order = 'date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Description', required=True, tracking=True)
    activity_id = fields.Many2one('activity.financial', 'Activité', 
                                 required=True, ondelete='cascade', tracking=True)
    amount = fields.Monetary('Montant', required=True, currency_field='currency_id', tracking=True)
    date = fields.Date('Date', required=True, default=fields.Date.context_today, tracking=True)
    
    category_id = fields.Many2one('activity.revenue.category', 'Catégorie', required=True)
    partner_id = fields.Many2one('res.partner', 'Client/Partenaire')
    
    # Pièce jointe
    attachment_ids = fields.Many2many('ir.attachment', string='Pièces jointes')
    
    # Champs liés
    currency_id = fields.Many2one(related='activity_id.currency_id', store=True)
    company_id = fields.Many2one(related='activity_id.company_id', store=True)
    
    # Suivi
    user_id = fields.Many2one('res.users', 'Saisi par', default=lambda self: self.env.user)
    notes = fields.Html('Notes')
    
    @api.constrains('amount')
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError(_("Le montant du revenu doit être positif."))
    
    @api.constrains('date', 'activity_id')
    def _check_date_in_activity_period(self):
        for record in self:
            activity = record.activity_id
            if activity.start_date and record.date < activity.start_date:
                raise ValidationError(_("La date du revenu ne peut pas être antérieure au début de l'activité."))
            if activity.end_date and record.date > activity.end_date:
                raise ValidationError(_("La date du revenu ne peut pas être postérieure à la fin de l'activité."))
