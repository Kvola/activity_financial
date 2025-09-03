/* JavaScript pour l'interface web des dépenses - expense_website.js - Odoo 17 */

/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, useRef, onMounted, onWillUnmount, useEnv } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

// Composant principal pour les formulaires de dépenses
class ExpenseFormWidget extends Component {
    static template = "activity_financial.expense_form";
    
    setup() {
        this.env = useEnv();
        this.rpc = useService("rpc");
        this.state = useState({
            currencySymbol: 'CFA',
            requireReceipt: false,
            files: [],
            isLoading: false
        });
        
        this.formRef = useRef("expenseForm");
        
        onMounted(() => {
            this._initializeForm();
            this._setupScrolling();
        });
    }
    
    _initializeForm() {
        // Initialiser la validation
        this._setupValidation();
        this._setupFileHandling();
        this._setupAutoResize();
        
        // Déclencher les événements initiaux
        setTimeout(() => {
            const categorySelect = document.getElementById('category_id');
            const activitySelect = document.getElementById('activity_id');
            
            if (categorySelect) categorySelect.dispatchEvent(new Event('change'));
            if (activitySelect) activitySelect.dispatchEvent(new Event('change'));
        }, 100);
    }
    
    _setupScrolling() {
        // Améliorer l'expérience de scroll pour les formulaires longs
        const formContainer = document.querySelector('.expense-form-container');
        if (formContainer) {
            // Ajouter smooth scroll
            formContainer.style.scrollBehavior = 'smooth';
            
            // Observer pour les erreurs de validation
            const observer = new MutationObserver((mutations) => {
                mutations.forEach((mutation) => {
                    if (mutation.type === 'childList') {
                        this._scrollToFirstError();
                    }
                });
            });
            
            observer.observe(formContainer, { childList: true, subtree: true });
        }
    }
    
    _scrollToFirstError() {
        const firstError = document.querySelector('.is-invalid, .alert-danger');
        if (firstError) {
            firstError.scrollIntoView({ 
                behavior: 'smooth', 
                block: 'center' 
            });
        }
    }
    
    _setupAutoResize() {
        const notesTextarea = document.getElementById('notes');
        if (notesTextarea) {
            const autoResize = () => {
                notesTextarea.style.height = 'auto';
                notesTextarea.style.height = Math.min(notesTextarea.scrollHeight, 200) + 'px';
            };
            
            notesTextarea.addEventListener('input', autoResize);
            // Initialiser
            setTimeout(autoResize, 100);
        }
    }
    
    _setupValidation() {
        const requiredFields = document.querySelectorAll('input[required], select[required], textarea[required]');
        requiredFields.forEach(field => {
            field.addEventListener('blur', () => this._validateField(field));
            field.addEventListener('change', () => this._validateField(field));
        });
        
        // Validation spéciale pour le montant
        const amountField = document.getElementById('amount');
        if (amountField) {
            amountField.addEventListener('input', () => {
                const value = parseFloat(amountField.value);
                if (value <= 0 && amountField.value !== '') {
                    this._showFieldError(amountField, "Le montant doit être supérieur à 0");
                } else {
                    this._clearFieldError(amountField);
                }
            });
        }
    }
    
    _setupFileHandling() {
        const fileInput = document.getElementById('attachment_1');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                this.state.files = Array.from(e.target.files);
                this._updateFileDisplay();
            });
        }
        
        // Drag and drop
        const dropZone = document.querySelector('.file-drop-zone');
        if (dropZone) {
            dropZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropZone.classList.add('dragover');
            });
            
            dropZone.addEventListener('dragleave', () => {
                dropZone.classList.remove('dragover');
            });
            
            dropZone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropZone.classList.remove('dragover');
                
                if (e.dataTransfer.files.length > 0) {
                    fileInput.files = e.dataTransfer.files;
                    this.state.files = Array.from(e.dataTransfer.files);
                    this._updateFileDisplay();
                }
            });
        }
    }
    
    _validateField(field) {
        if (field.required && !field.value.trim()) {
            this._showFieldError(field, "Ce champ est obligatoire");
            return false;
        }
        
        this._clearFieldError(field);
        return true;
    }
    
    _showFieldError(field, message) {
        field.classList.add('is-invalid');
        field.classList.remove('is-valid');
        
        // Créer ou mettre à jour le message d'erreur
        let errorDiv = field.nextElementSibling;
        if (!errorDiv || !errorDiv.classList.contains('invalid-feedback')) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'invalid-feedback';
            field.parentNode.insertBefore(errorDiv, field.nextSibling);
        }
        
        errorDiv.textContent = message;
    }
    
    _clearFieldError(field) {
        field.classList.remove('is-invalid');
        field.classList.add('is-valid');
        
        const errorDiv = field.nextElementSibling;
        if (errorDiv && errorDiv.classList.contains('invalid-feedback')) {
            errorDiv.remove();
        }
    }
    
    _updateFileDisplay() {
        // Mettre à jour l'affichage des fichiers (à implémenter selon le besoin)
        console.log('Files updated:', this.state.files);
    }
    
    async onSubmit(ev) {
        ev.preventDefault();
        
        // Validation avant soumission
        const isValid = this._validateForm();
        if (!isValid) {
            this._scrollToFirstError();
            return;
        }
        
        this.state.isLoading = true;
        
        try {
            const formData = new FormData(this.formRef.el);
            
            // Ajouter les fichiers supplémentaires
            this.state.files.forEach((file, index) => {
                formData.append(`attachment_${index + 1}`, file);
            });
            
            // Soumettre le formulaire
            const response = await this.rpc(this.formRef.el.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            if (response.redirect) {
                window.location.href = response.redirect;
            }
            
        } catch (error) {
            console.error('Erreur lors de la soumission:', error);
            this.state.isLoading = false;
        }
    }
    
    _validateForm() {
        let isValid = true;
        const requiredFields = this.formRef.el.querySelectorAll('[required]');
        
        requiredFields.forEach(field => {
            if (!this._validateField(field)) {
                isValid = false;
            }
        });
        
        return isValid;
    }
}

// Composant pour la gestion du scrolling
class ScrollManager extends Component {
    setup() {
        onMounted(() => {
            this._setupGlobalScrolling();
            this._setupNavigation();
        });
    }
    
    _setupGlobalScrolling() {
        // Smooth scroll pour tous les éléments avec beaucoup de contenu
        const scrollableElements = document.querySelectorAll('.form-select, .form-control, .notes-display');
        scrollableElements.forEach(element => {
            element.addEventListener('focus', () => {
                element.scrollTop = 0;
            });
        });
        
        // Scroll automatique vers les erreurs au chargement
        this._scrollToErrorOnLoad();
    }
    
    _scrollToErrorOnLoad() {
        setTimeout(() => {
            const firstError = document.querySelector('.is-invalid, .alert-danger');
            if (firstError) {
                firstError.scrollIntoView({ 
                    behavior: 'smooth', 
                    block: 'center' 
                });
            }
        }, 300);
    }
    
    _setupNavigation() {
        // Gestion de la navigation avec sauvegarde de la position de scroll
        const expenseLinks = document.querySelectorAll('a[href*="/expenses"]');
        expenseLinks.forEach(link => {
            link.addEventListener('click', () => {
                sessionStorage.setItem('expenseScrollY', window.scrollY.toString());
            });
        });
        
        // Restaurer la position de scroll si on revient
        const savedScrollY = sessionStorage.getItem('expenseScrollY');
        if (savedScrollY && window.location.pathname.includes('/expenses')) {
            window.scrollTo(0, parseInt(savedScrollY));
            sessionStorage.removeItem('expenseScrollY');
        }
    }
}

// Enregistrement des composants
registry.category("public_components").add("ExpenseFormWidget", ExpenseFormWidget);
registry.category("public_components").add("ScrollManager", ScrollManager);

// Fonctions globales pour la modal d'image
function openImageModal(src) {
    const modalImage = document.getElementById('modalImage');
    const imageModal = document.getElementById('imageModal');
    
    if (modalImage && imageModal) {
        modalImage.src = src;
        const modal = new bootstrap.Modal(imageModal);
        modal.show();
    }
}

// Initialisation au chargement du document
document.addEventListener('DOMContentLoaded', function() {
    // Auto-resize pour les textarea
    function setupAutoResize() {
        const textareas = document.querySelectorAll('textarea');
        textareas.forEach(textarea => {
            const resize = () => {
                textarea.style.height = 'auto';
                textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
            };
            
            textarea.addEventListener('input', resize);
            setTimeout(resize, 100);
        });
    }
    
    // Gestion des catégories avec justificatif obligatoire
    function setupCategoryValidation() {
        const categorySelect = document.getElementById('category_id');
        const receiptWarning = document.getElementById('receipt-required-warning');
        
        if (categorySelect && receiptWarning) {
            categorySelect.addEventListener('change', function() {
                const selectedOption = this.options[this.selectedIndex];
                const requireReceipt = selectedOption.getAttribute('data-require-receipt') === 'True';
                
                receiptWarning.classList.toggle('d-none', !requireReceipt);
            });
            
            // Déclencher l'événement change initial
            categorySelect.dispatchEvent(new Event('change'));
        }
    }
    
    // Gestion des suppressions d'attachments
    function setupAttachmentDeletion() {
        const deleteButtons = document.querySelectorAll('.delete-attachment');
        deleteButtons.forEach(button => {
            button.addEventListener('click', function(e) {
                e.preventDefault();
                const attachmentId = this.getAttribute('data-attachment-id');
                
                if (confirm('Êtes-vous sûr de vouloir supprimer ce fichier ?')) {
                    // Animation de suppression
                    const listItem = this.closest('.list-group-item');
                    if (listItem) {
                        listItem.style.transition = 'opacity 0.3s ease';
                        listItem.style.opacity = '0';
                        setTimeout(() => {
                            listItem.remove();
                            
                            // Appel AJAX pour suppression réelle
                            fetch('/expenses/attachment/delete', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json',
                                    'X-Requested-With': 'XMLHttpRequest'
                                },
                                body: JSON.stringify({ attachment_id: attachmentId })
                            }).catch(console.error);
                        }, 300);
                    }
                }
            });
        });
    }
    
    // Initialiser tous les composants
    setupAutoResize();
    setupCategoryValidation();
    setupAttachmentDeletion();
    
    // Smooth scroll pour les ancres internes
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });
});