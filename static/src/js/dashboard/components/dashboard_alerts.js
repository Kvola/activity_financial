/** @odoo-module **/

import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class DashboardAlerts extends Component {
    static template = "activity_financial.DashboardAlerts";
    static props = {
        alerts: Array
    };

    setup() {
        this.action = useService("action");
        this.notification = useService("notification");
    }

    getAlertClass(type) {
        const classes = {
            'warning': 'alert-warning',
            'danger': 'alert-danger', 
            'success': 'alert-success',
            'info': 'alert-info'
        };
        return `alert ${classes[type] || 'alert-info'} mb-2`;
    }

    getAlertIcon(type) {
        const icons = {
            'warning': 'fa-exclamation-triangle',
            'danger': 'fa-exclamation-circle',
            'success': 'fa-check-circle',
            'info': 'fa-info-circle'
        };
        return `fa ${icons[type] || 'fa-info-circle'}`;
    }

    async onAlertClick(alert) {
        try {
            if (!alert.action) return;

            // Gestion des actions Odoo
            if (typeof alert.action === 'object' && alert.action.type === 'ir.actions.act_window') {
                await this.action.doAction(alert.action);
            }
            // Gestion des références d'actions Odoo
            else if (typeof alert.action === 'string' && alert.action.includes('.')) {
                await this.action.doAction(alert.action);
            }
            // Gestion des liens directs et sections
            else if (typeof alert.action === 'string') {
                if (alert.action.startsWith('#')) {
                    // Navigation vers une section de la page
                    this.scrollToSection(alert.action.substring(1));
                } else if (alert.action.startsWith('http')) {
                    // Lien externe
                    window.open(alert.action, '_blank');
                } else {
                    // Action personnalisée
                    await this.handleCustomAction(alert.action, alert);
                }
            }
        } catch (error) {
            console.error("Erreur lors du clic sur l'alerte:", error);
            this.notification.add(
                "Erreur lors de l'ouverture de l'alerte",
                { type: "danger" }
            );
        }
    }

    async handleCustomAction(actionName, alert) {
        // Gestion des actions personnalisées
        switch (actionName) {
            case 'refresh_dashboard':
                // Déclencher un rafraîchissement du dashboard parent
                this.env.bus.trigger('dashboard:refresh');
                break;
            case 'show_details':
                this.notification.add(alert.message, { type: alert.type });
                break;
            default:
                console.warn(`Action non reconnue: ${actionName}`);
        }
    }

    scrollToSection(sectionId) {
        // Chercher l'élément par ID ou par classe
        const element = document.getElementById(sectionId) || 
                       document.querySelector(`.${sectionId}`);
        
        if (element) {
            // Calculer la position en tenant compte du header fixe
            const headerHeight = document.querySelector('.o_sticky_header')?.offsetHeight || 80;
            const elementPosition = element.offsetTop - headerHeight - 20;
            
            // Scroll fluide
            const scrollContainer = document.querySelector('.o_dashboard_content');
            if (scrollContainer) {
                scrollContainer.scrollTo({
                    top: Math.max(0, elementPosition),
                    behavior: 'smooth'
                });
            } else {
                element.scrollIntoView({ 
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        }
    }

    get hasAlerts() {
        return this.props.alerts && this.props.alerts.length > 0;
    }

    get alertsCount() {
        return this.props.alerts ? this.props.alerts.length : 0;
    }

    get alertsByType() {
        if (!this.props.alerts) return {};

        return this.props.alerts.reduce((acc, alert) => {
            if (!acc[alert.type]) {
                acc[alert.type] = [];
            }
            acc[alert.type].push(alert);
            return acc;
        }, {});
    }

    get priorityAlerts() {
        if (!this.props.alerts) return [];
        
        // Trier les alertes par priorité (danger > warning > info > success)
        const priority = { 'danger': 4, 'warning': 3, 'info': 2, 'success': 1 };
        
        return [...this.props.alerts].sort((a, b) => {
            return (priority[b.type] || 0) - (priority[a.type] || 0);
        });
    }

    dismissAlert(alert, event) {
        if (event) {
            event.stopPropagation();
        }
        
        // Émettre un événement pour informer le parent
        this.env.bus.trigger('alert:dismiss', { alert });
        
        this.notification.add(
            "Alerte masquée",
            { type: "info" }
        );
    }

    markAsRead(alert, event) {
        if (event) {
            event.stopPropagation();
        }
        
        // Marquer l'alerte comme lue
        this.env.bus.trigger('alert:read', { alert });
    }
}