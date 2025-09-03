# wizard/expense_reject_wizard.py
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ActivityExpenseRejectWizard(models.TransientModel):
    _name = 'activity.expense.reject.wizard'
    _description = 'Assistant de Rejet de Dépense'

    expense_id = fields.Many2one('activity.expense', 'Dépense', required=True)
    rejection_reason = fields.Text('Raison du rejet', required=True,
                                 help="Expliquez pourquoi cette dépense est rejetée")
    
    def action_reject_expense(self):
        """Rejeter la dépense avec la raison fournie"""
        self.ensure_one()
        
        if not self.rejection_reason.strip():
            raise ValidationError(_("Vous devez fournir une raison pour le rejet."))
        
        # Mettre à jour la dépense
        self.expense_id.write({
            'state': 'rejected',
            'rejection_reason': self.rejection_reason
        })
        
        # Envoyer une notification à l'utilisateur
        self.expense_id.message_post(
            body=_("Dépense rejetée. Raison: %s") % self.rejection_reason,
            message_type='notification',
            partner_ids=[self.expense_id.user_id.partner_id.id]
        )
        
        return {'type': 'ir.actions.act_window_close'}