/** @odoo-module **/

import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class DashboardKPI extends Component {
    static template = "activity_financial.DashboardKPI";
    static props = {
        kpi: Object,
        onClick: { type: Function, optional: true }
    };

    setup() {
        this.action = useService("action");
    }

    get kpiClass() {
        const color = this.props.kpi.color || 'primary';
        return `bg-${color} text-white`;
    }

    get iconClass() {
        return `fa ${this.props.kpi.icon || 'fa-info-circle'}`;
    }

    get formattedValue() {
        const value = this.props.kpi.value;
        const type = this.props.kpi.type;
        const currency = this.props.kpi.currency || 'CFA';
        
        if (type === 'currency') {
            return this.formatCurrency(value, currency);
        } else if (type === 'percentage') {
            return `${Math.round(parseFloat(value) * 10) / 10}%`;
        } else if (type === 'number') {
            return this.formatNumber(value);
        }
        
        return value?.toString() || '0';
    }

    formatCurrency(amount, currency = 'CFA') {
        try {
            if (currency === 'CFA' || currency === 'FCFA') {
                return new Intl.NumberFormat('fr-FR', {
                    style: 'currency',
                    currency: 'XOF',
                    minimumFractionDigits: 0,
                    maximumFractionDigits: 0
                }).format(amount || 0);
            } else {
                return new Intl.NumberFormat('fr-FR', {
                    style: 'currency',
                    currency: 'XOF',
                    minimumFractionDigits: 0,
                    maximumFractionDigits: 0
                }).format(amount || 0);
            }
        } catch (error) {
            // Fallback si la devise n'est pas supportée
            return `${this.formatNumber(amount)} ${currency}`;
        }
    }

    formatNumber(number) {
        try {
            return new Intl.NumberFormat('fr-FR', {
                maximumFractionDigits: 0
            }).format(number || 0);
        } catch (error) {
            return (number || 0).toString();
        }
    }

    onClick() {
        try {
            if (this.props.kpi.action) {
                if (typeof this.props.kpi.action === 'object' && this.props.kpi.action.type === 'ir.actions.act_window') {
                    // Action Odoo standard
                    this.action.doAction(this.props.kpi.action);
                } else if (typeof this.props.kpi.action === 'string') {
                    // Action custom ou référence
                    this.action.doAction(this.props.kpi.action);
                }
            } else if (this.props.onClick) {
                // Fonction callback personnalisée
                this.props.onClick();
            }
        } catch (error) {
            console.error('Erreur lors du clic sur le KPI:', error);
        }
    }

    get trendIcon() {
        const trend = this.props.kpi.trend;
        if (trend > 0) {
            return 'fa-arrow-up text-success';
        } else if (trend < 0) {
            return 'fa-arrow-down text-danger';
        }
        return 'fa-minus text-muted';
    }

    get trendText() {
        const trend = this.props.kpi.trend;
        if (trend && Math.abs(trend) > 0.1) {
            const sign = trend > 0 ? '+' : '';
            return `${sign}${trend.toFixed(1)}%`;
        }
        return '';
    }

    get hasTrend() {
        return this.props.kpi.trend !== undefined && this.props.kpi.trend !== null;
    }
}