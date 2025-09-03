/** @odoo-module **/

import { Component, onMounted, onWillUnmount, useRef } from "@odoo/owl";
import { loadJS } from "@web/core/assets";

export class DashboardChart extends Component {
    static template = "activity_financial.DashboardChart";
    static props = {
        title: String,
        chartData: Object,
        height: { type: String, optional: true }
    };

    setup() {
        this.chartRef = useRef("chart");
        this.chart = null;
        this.isDestroyed = false;

        onMounted(async () => {
            await this.loadChartLibrary();
            if (!this.isDestroyed) {
                this.renderChart();
            }
        });

        onWillUnmount(() => {
            this.isDestroyed = true;
            this.destroyChart();
        });
    }

    async loadChartLibrary() {
        try {
            // Vérifier si Chart.js est déjà chargé
            if (typeof window.Chart === 'undefined') {
                await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/3.9.1/chart.min.js");
            }
            return window.Chart;
        } catch (error) {
            console.error("Erreur lors du chargement de Chart.js:", error);
            throw error;
        }
    }

    renderChart() {
        if (this.isDestroyed || !this.chartRef.el || !this.props.chartData) {
            return;
        }

        // Vérifier que nous avons des données à afficher
        if (!this.props.chartData.labels || this.props.chartData.labels.length === 0) {
            return;
        }

        const ctx = this.chartRef.el.getContext('2d');
        if (!ctx) return;
        
        // Détruire le graphique existant
        this.destroyChart();

        // Configuration par défaut
        const defaultColors = [
            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', 
            '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF'
        ];

        let config = {
            type: this.props.chartData.type || 'bar',
            data: {
                labels: this.props.chartData.labels || [],
                datasets: this._processDatasets(this.props.chartData.datasets || [], defaultColors)
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    title: {
                        display: false // Le titre est géré par le template
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                const label = context.dataset.label || '';
                                const value = this.formatTooltipValue(context.parsed.y || context.parsed);
                                return `${label}: ${value}`;
                            }
                        }
                    }
                },
                scales: this.getScaleConfig(),
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        };

        // Configuration spécifique pour les graphiques circulaires
        if (config.type === 'doughnut' || config.type === 'pie') {
            delete config.options.scales;
            config.options.plugins.legend.position = 'right';
        }

        // Configuration pour les barres horizontales
        if (config.type === 'horizontalBar') {
            config.type = 'bar';
            config.options.indexAxis = 'y';
        }

        try {
            this.chart = new Chart(ctx, config);
            
            // Stocker l'instance pour cleanup
            this.chartRef.el.chartInstance = this.chart;
            this.chartRef.el.setAttribute('data-chart-title', this.props.title);
        } catch (error) {
            console.error("Erreur lors de la création du graphique:", error);
        }
    }

    _processDatasets(datasets, defaultColors) {
        return datasets.map((dataset, index) => {
            // Ajouter des couleurs par défaut si manquantes
            if (!dataset.backgroundColor && !dataset.borderColor) {
                if (dataset.data && Array.isArray(dataset.data)) {
                    // Pour les datasets avec plusieurs points de données
                    dataset.backgroundColor = defaultColors.slice(0, dataset.data.length);
                } else {
                    // Pour un dataset unique
                    dataset.backgroundColor = defaultColors[index % defaultColors.length];
                }
                dataset.borderColor = dataset.backgroundColor;
            }

            // Configuration par défaut pour les datasets
            return {
                tension: 0.4,
                borderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 6,
                ...dataset
            };
        });
    }

    getScaleConfig() {
        const chartType = this.props.chartData.type;
        
        if (chartType === 'doughnut' || chartType === 'pie') {
            return undefined;
        }

        const isHorizontal = chartType === 'horizontalBar';
        
        return {
            x: {
                beginAtZero: !isHorizontal,
                grid: {
                    display: true,
                    color: 'rgba(0,0,0,0.1)'
                },
                ticks: isHorizontal ? {
                    callback: (value) => this.formatAxisValue(value)
                } : {}
            },
            y: {
                beginAtZero: isHorizontal,
                grid: {
                    display: true,
                    color: 'rgba(0,0,0,0.1)'
                },
                ticks: !isHorizontal ? {
                    callback: (value) => this.formatAxisValue(value)
                } : {}
            }
        };
    }

    formatAxisValue(value) {
        if (typeof value !== 'number') return value;

        // Formater les valeurs monétaires
        if (Math.abs(value) >= 1000000) {
            return (value / 1000000).toFixed(1) + 'MCFA';
        } else if (Math.abs(value) >= 1000) {
            return (value / 1000).toFixed(0) + 'kCFA';
        } else {
            return Math.round(value).toString() + 'CFA';
        }
    }

    formatTooltipValue(value) {
        if (typeof value !== 'number') return value;

        try {
            return new Intl.NumberFormat('fr-FR', {
                style: 'currency',
                currency: 'XOF',
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            }).format(value);
        } catch (error) {
            return value.toString() + 'CFA';
        }
    }

    destroyChart() {
        if (this.chart) {
            try {
                this.chart.destroy();
                this.chart = null;
            } catch (error) {
                console.warn("Erreur lors de la destruction du graphique:", error);
            }
        }
    }

    // Méthode pour redimensionner le graphique
    resize() {
        if (this.chart && typeof this.chart.resize === 'function') {
            this.chart.resize();
        }
    }

    // Méthode pour mettre à jour les données du graphique
    updateData(newData) {
        if (!this.chart || this.isDestroyed) return;

        try {
            this.chart.data.labels = newData.labels || [];
            this.chart.data.datasets = this._processDatasets(newData.datasets || [], this.getDefaultColors());
            this.chart.update('active');
        } catch (error) {
            console.error("Erreur lors de la mise à jour du graphique:", error);
            // Re-render complet en cas d'erreur
            this.renderChart();
        }
    }

    getDefaultColors() {
        return [
            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', 
            '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF'
        ];
    }
}