from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError, AccessError
import base64
import json


class ActivityExpenseController(http.Controller):

    @http.route(['/expenses', '/expenses/page/<int:page>'], type='http', auth="user", website=True)
    def expense_list(self, page=1, search='', activity_id=None, state=None, **kwargs):
        """Liste des dépenses de l'utilisateur"""
        
        domain = [('user_id', '=', request.env.user.id)]
        
        if search:
            domain.append(('name', 'ilike', search))
        if activity_id:
            domain.append(('activity_id', '=', int(activity_id)))
        if state:
            domain.append(('state', '=', state))
        
        # Pagination
        expense_count = request.env['activity.expense'].search_count(domain)
        pager = request.website.pager(
            url='/expenses',
            total=expense_count,
            page=page,
            step=10,
            url_args={'search': search, 'activity_id': activity_id, 'state': state}
        )
        
        expenses = request.env['activity.expense'].search(
            domain,
            limit=10,
            offset=pager['offset'],
            order='date desc'
        )
        
        # Récupérer les activités pour le filtre
        activities = request.env['activity.financial'].search([
            ('state', 'in', ['confirmed', 'active']),
            '|',
            ('responsible_id', '=', request.env.user.id),
            ('responsible_id', '=', False)
        ])
        
        values = {
            'expenses': expenses,
            'activities': activities,
            'pager': pager,
            'search': search,
            'current_activity_id': int(activity_id) if activity_id else None,
            'current_state': state,
            'states': request.env['activity.expense']._fields['state'].selection
        }
        
        return request.render('activity_financial.expense_list_template', values)

    @http.route('/expenses/new', type='http', auth="user", website=True)
    def expense_new(self, **kwargs):
        """Formulaire de création d'une nouvelle dépense"""
        
        # Récupérer les activités disponibles
        activities = request.env['activity.financial'].search([
            ('state', 'in', ['confirmed', 'active']),
            '|',
            ('responsible_id', '=', request.env.user.id),
            ('responsible_id', '=', False)
        ])
        
        if not activities:
            return request.render('activity_financial.no_activities_template')
        
        # Récupérer les catégories de dépenses
        categories = request.env['activity.expense.category'].search([
            ('active', '=', True)
        ])
        
        # Récupérer les fournisseurs
        partners = request.env['res.partner'].search([
            ('is_company', '=', True),
            ('supplier_rank', '>', 0)
        ], limit=100)
        
        values = {
            'activities': activities,
            'categories': categories,
            'partners': partners,
            'default_activity_id': kwargs.get('activity_id'),
            'today': request.env['ir.fields'].Date.today()
        }
        
        return request.render('activity_financial.expense_form_template', values)

    @http.route('/expenses/create', type='http', auth="user", website=True, methods=['POST'], csrf=False)
    def expense_create(self, **post):
        """Créer une nouvelle dépense"""
        
        try:
            # Validation des données
            required_fields = ['name', 'activity_id', 'amount', 'date', 'category_id']
            for field in required_fields:
                if not post.get(field):
                    return request.render('activity_financial.expense_error_template', {
                        'error': f'Le champ {field} est requis.'
                    })
            
            # Préparer les valeurs
            vals = {
                'name': post.get('name'),
                'activity_id': int(post.get('activity_id')),
                'amount': float(post.get('amount')),
                'date': post.get('date'),
                'category_id': int(post.get('category_id')),
                'user_id': request.env.user.id,
                'notes': post.get('notes', ''),
            }
            
            # Ajouter le fournisseur si spécifié
            if post.get('partner_id'):
                vals['partner_id'] = int(post.get('partner_id'))
            
            # Créer la dépense
            expense = request.env['activity.expense'].sudo().create(vals)
            
            # Traiter les fichiers joints
            attachments = []
            for field_name in post:
                if field_name.startswith('attachment_'):
                    file_data = post.get(field_name)
                    if hasattr(file_data, 'read'):
                        attachment = request.env['ir.attachment'].sudo().create({
                            'name': file_data.filename,
                            'datas': base64.b64encode(file_data.read()),
                            'res_model': 'activity.expense',
                            'res_id': expense.id,
                            'type': 'binary'
                        })
                        attachments.append(attachment.id)
            
            if attachments:
                expense.sudo().write({'attachment_ids': [(6, 0, attachments)]})
            
            # Redirection avec message de succès
            return request.redirect(f'/expenses/{expense.id}?message=created')
            
        except (ValueError, ValidationError) as e:
            return request.render('activity_financial.expense_error_template', {
                'error': str(e)
            })

    @http.route('/expenses/<int:expense_id>', type='http', auth="user", website=True)
    def expense_detail(self, expense_id, message=None, **kwargs):
        """Détail d'une dépense"""
        
        try:
            expense = request.env['activity.expense'].browse(expense_id)
            
            # Vérifier les droits d'accès
            if expense.user_id != request.env.user and not request.env.user.has_group('base.group_system'):
                return request.render('website.403')
            
            # Messages flash
            flash_message = None
            if message == 'created':
                flash_message = {
                    'type': 'success',
                    'text': 'Dépense créée avec succès!'
                }
            elif message == 'updated':
                flash_message = {
                    'type': 'success', 
                    'text': 'Dépense mise à jour avec succès!'
                }
            elif message == 'submitted':
                flash_message = {
                    'type': 'info',
                    'text': 'Dépense soumise pour approbation!'
                }
            
            values = {
                'expense': expense,
                'flash_message': flash_message
            }
            
            return request.render('activity_financial.expense_detail_template', values)
            
        except Exception as e:
            return request.render('activity_financial.expense_error_template', {
                'error': 'Dépense non trouvée.'
            })

    @http.route('/expenses/<int:expense_id>/edit', type='http', auth="user", website=True)
    def expense_edit(self, expense_id, **kwargs):
        """Formulaire d'édition d'une dépense"""
        
        try:
            expense = request.env['activity.expense'].browse(expense_id)
            
            # Vérifier les droits et l'état
            if expense.user_id != request.env.user:
                return request.render('website.403')
            
            if expense.state not in ['draft', 'rejected']:
                return request.render('activity_financial.expense_error_template', {
                    'error': 'Cette dépense ne peut plus être modifiée.'
                })
            
            # Récupérer les données pour les sélections
            activities = request.env['activity.financial'].search([
                ('state', 'in', ['confirmed', 'active']),
                '|',
                ('responsible_id', '=', request.env.user.id),
                ('responsible_id', '=', False)
            ])
            
            categories = request.env['activity.expense.category'].search([
                ('active', '=', True)
            ])
            
            partners = request.env['res.partner'].search([
                ('is_company', '=', True),
                ('supplier_rank', '>', 0)
            ], limit=100)
            
            values = {
                'expense': expense,
                'activities': activities,
                'categories': categories,
                'partners': partners,
                'edit_mode': True
            }
            
            return request.render('activity_financial.expense_form_template', values)
            
        except Exception as e:
            return request.render('activity_financial.expense_error_template', {
                'error': 'Dépense non trouvée.'
            })

    @http.route('/expenses/<int:expense_id>/update', type='http', auth="user", website=True, methods=['POST'], csrf=False)
    def expense_update(self, expense_id, **post):
        """Mettre à jour une dépense"""
        
        try:
            expense = request.env['activity.expense'].browse(expense_id)
            
            # Vérifier les droits et l'état
            if expense.user_id != request.env.user:
                return request.render('website.403')
            
            if expense.state not in ['draft', 'rejected']:
                return request.render('activity_financial.expense_error_template', {
                    'error': 'Cette dépense ne peut plus être modifiée.'
                })
            
            # Préparer les valeurs de mise à jour
            vals = {
                'name': post.get('name'),
                'amount': float(post.get('amount')),
                'date': post.get('date'),
                'category_id': int(post.get('category_id')),
                'notes': post.get('notes', ''),
            }
            
            if post.get('partner_id'):
                vals['partner_id'] = int(post.get('partner_id'))
            else:
                vals['partner_id'] = False
            
            # Mettre à jour
            expense.sudo().write(vals)
            
            # Traiter les nouveaux fichiers
            attachments = []
            for field_name in post:
                if field_name.startswith('attachment_'):
                    file_data = post.get(field_name)
                    if hasattr(file_data, 'read'):
                        attachment = request.env['ir.attachment'].sudo().create({
                            'name': file_data.filename,
                            'datas': base64.b64encode(file_data.read()),
                            'res_model': 'activity.expense',
                            'res_id': expense.id,
                            'type': 'binary'
                        })
                        attachments.append(attachment.id)
            
            if attachments:
                current_attachments = expense.attachment_ids.ids
                expense.sudo().write({'attachment_ids': [(6, 0, current_attachments + attachments)]})
            
            return request.redirect(f'/expenses/{expense_id}?message=updated')
            
        except (ValueError, ValidationError) as e:
            return request.render('activity_financial.expense_error_template', {
                'error': str(e)
            })

    @http.route('/expenses/<int:expense_id>/submit', type='http', auth="user", website=True, methods=['POST'], csrf=False)
    def expense_submit(self, expense_id, **kwargs):
        """Soumettre une dépense pour approbation"""
        
        try:
            expense = request.env['activity.expense'].browse(expense_id)
            
            # Vérifier les droits
            if expense.user_id != request.env.user:
                return request.render('website.403')
            
            # Soumettre
            expense.sudo().action_submit()
            
            return request.redirect(f'/expenses/{expense_id}?message=submitted')
            
        except ValidationError as e:
            return request.render('activity_financial.expense_error_template', {
                'error': str(e)
            })

    @http.route('/expenses/<int:expense_id>/delete', type='http', auth="user", website=True, methods=['POST'], csrf=False)
    def expense_delete(self, expense_id, **kwargs):
        """Supprimer une dépense"""
        
        try:
            expense = request.env['activity.expense'].browse(expense_id)
            
            # Vérifier les droits et l'état
            if expense.user_id != request.env.user:
                return request.render('website.403')
            
            if expense.state != 'draft':
                return request.render('activity_financial.expense_error_template', {
                    'error': 'Seules les dépenses en brouillon peuvent être supprimées.'
                })
            
            expense.sudo().unlink()
            
            return request.redirect('/expenses?message=deleted')
            
        except Exception as e:
            return request.render('activity_financial.expense_error_template', {
                'error': 'Erreur lors de la suppression.'
            })

    @http.route('/expenses/attachment/<int:attachment_id>/delete', type='json', auth="user")
    def delete_attachment(self, attachment_id, **kwargs):
        """Supprimer un fichier joint"""
        
        try:
            attachment = request.env['ir.attachment'].browse(attachment_id)
            expense = request.env['activity.expense'].browse(attachment.res_id)
            
            # Vérifier les droits
            if expense.user_id != request.env.user or expense.state not in ['draft', 'rejected']:
                return {'success': False, 'error': 'Non autorisé'}
            
            attachment.sudo().unlink()
            
            return {'success': True}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/api/activities', type='json', auth="user")
    def get_activities(self, **kwargs):
        """API pour récupérer les activités disponibles"""
        
        activities = request.env['activity.financial'].search([
            ('state', 'in', ['confirmed', 'active']),
            '|',
            ('responsible_id', '=', request.env.user.id),
            ('responsible_id', '=', False)
        ])
        
        return [{
            'id': activity.id,
            'name': activity.display_name,
            'currency_symbol': activity.currency_id.symbol
        } for activity in activities]

    @http.route('/api/expense_categories', type='json', auth="user")
    def get_expense_categories(self, **kwargs):
        """API pour récupérer les catégories de dépenses"""
        
        categories = request.env['activity.expense.category'].search([
            ('active', '=', True)
        ])
        
        return [{
            'id': category.id,
            'name': category.name,
            'require_receipt': category.require_receipt
        } for category in categories]