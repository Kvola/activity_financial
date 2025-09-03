/** @odoo-module **/

import { Component, useState, onWillStart, onMounted, onWillUnmount, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { DashboardKPI } from "./components/dashboard_kpi";
import { DashboardChart } from "./components/dashboard_chart";
import { DashboardAlerts } from "./components/dashboard_alerts";

export class ActivityFinancialDashboard extends Component {
    static template = "activity_financial.Dashboard";
    static components = { DashboardKPI, DashboardChart, DashboardAlerts };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        
        // Références pour le scroll
        this.scrollContainerRef = useRef("scrollContainer");
        
        this.state = useState({
            data: {
                kpis: {
                    total_activities: 0,
                    active_activities: 0,
                    total_revenue: 0,
                    total_expense: 0,
                    net_result: 0,
                    budget_usage: 0
                },
                charts: {
                    revenue_trend: { type: 'line', labels: [], datasets: [] },
                    expense_by_category: { type: 'doughnut', labels: [], datasets: [] },
                    budget_analysis: { type: 'bar', labels: [], datasets: [] },
                    top_activities: { type: 'horizontalBar', labels: [], datasets: [] },
                    monthly_comparison: { type: 'line', labels: [], datasets: [] }
                },
                alerts: [],
                activities_count: 0,
                currency_symbol: "CFA"
            },
            period: "current_year",
            loading: true,
            error: null
        });

        onWillStart(() => this.loadDashboardData());
        onMounted(() => {
            this.initializeScrollFeatures();
            this.addKeyboardListeners();
        });
        onWillUnmount(() => {
            this.cleanupScrollFeatures();
            this.removeKeyboardListeners();
        });
    }

    // =================== CHARGEMENT DES DONNÉES ===================

    async loadDashboardData() {
        try {
            this.state.loading = true;
            this.state.error = null;
            
            const data = await this.orm.call(
                "activity.financial",
                "get_dashboard_data",
                [],
                { period: this.state.period }
            );
            
            // Vérifier si on a une erreur dans les données retournées
            if (data.error) {
                throw new Error(data.error);
            }
            
            this.state.data = { ...this.state.data, ...data };

            // Scroll vers le haut après le chargement
            setTimeout(() => {
                this.scrollToTop();
            }, 200);
            
        } catch (error) {
            console.error("Erreur lors du chargement des données:", error);
            this.state.error = error.message || "Impossible de charger les données du tableau de bord";
            
            // Charger des données de démo en cas d'erreur
            await this.loadDemoData();
            
            this.notification.add(
                "Données de démonstration chargées (erreur de connexion)",
                { type: "warning" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    async loadDemoData() {
        // Données de démonstration avec structure complète
        this.state.data = {
            kpis: {
                total_activities: 12,
                active_activities: 8,
                total_revenue: 125000,
                total_expense: 89000,
                net_result: 36000,
                budget_usage: 74.2,
                total_budget: 120000
            },
            charts: {
                revenue_trend: {
                    type: 'line',
                    labels: ['Jan 2024', 'Fév 2024', 'Mar 2024', 'Avr 2024', 'Mai 2024', 'Jun 2024'],
                    datasets: [{
                        label: 'Revenus',
                        data: [18000, 22500, 17200, 24800, 26200, 28300],
                        borderColor: '#36A2EB',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                expense_by_category: {
                    type: 'doughnut',
                    labels: ['Formation', 'Matériel', 'Déplacement', 'Communication', 'Autres'],
                    datasets: [{
                        data: [25000, 18000, 15000, 12000, 8000],
                        backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF']
                    }]
                },
                budget_analysis: {
                    type: 'bar',
                    labels: ['Formation', 'Matériel', 'Déplacement', 'Communication', 'Marketing'],
                    datasets: [{
                        label: 'Budget',
                        data: [30000, 20000, 18000, 15000, 12000],
                        backgroundColor: 'rgba(54, 162, 235, 0.6)',
                        borderColor: '#36A2EB',
                        borderWidth: 1
                    }, {
                        label: 'Dépensé',
                        data: [25000, 18000, 15000, 12000, 8000],
                        backgroundColor: 'rgba(255, 99, 132, 0.6)',
                        borderColor: '#FF6384',
                        borderWidth: 1
                    }]
                },
                top_activities: {
                    type: 'horizontalBar',
                    labels: ['Projet Alpha', 'Initiative Beta', 'Programme Gamma', 'Mission Delta'],
                    datasets: [{
                        label: 'Résultat Net',
                        data: [25000, 18000, 12000, 8000],
                        backgroundColor: ['#4BC0C0', '#36A2EB', '#FFCE56', '#FF6384']
                    }]
                },
                monthly_comparison: {
                    type: 'line',
                    labels: ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun'],
                    datasets: [{
                        label: 'Revenus',
                        data: [18000, 22500, 17200, 24800, 26200, 28300],
                        borderColor: '#36A2EB',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.4,
                        fill: true
                    }, {
                        label: 'Dépenses',
                        data: [14000, 16200, 13800, 18500, 19100, 21200],
                        borderColor: '#FF6384',
                        backgroundColor: 'rgba(255, 99, 132, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                }
            },
            alerts: [
                {
                    type: 'warning',
                    title: 'Budget Formation en alerte',
                    message: 'Le budget formation a atteint 83% de son allocation',
                    action: '#budget_analysis',
                    count: 1
                },
                {
                    type: 'info',
                    title: '3 dépenses en attente',
                    message: 'Des dépenses sont en attente d\'approbation',
                    action: '#pending_expenses',
                    count: 3
                },
                {
                    type: 'success',
                    title: 'Objectifs atteints',
                    message: '2 activités ont dépassé leurs objectifs de revenus',
                    action: '#top_activities',
                    count: 2
                }
            ],
            currency_symbol: "CFA",
            activities_count: 12,
            last_update: new Date().toLocaleString('fr-FR')
        };
    }

    // =================== FONCTIONNALITÉS DE SCROLL ===================

    initializeScrollFeatures() {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (!scrollContainer) return;

        // Gestion de l'indicateur de progression du scroll
        this.updateScrollProgress = () => {
            const scrollTop = scrollContainer.scrollTop;
            const scrollHeight = scrollContainer.scrollHeight - scrollContainer.clientHeight;
            const scrollProgress = scrollHeight > 0 ? (scrollTop / scrollHeight) * 100 : 0;
            
            // Mettre à jour la variable CSS pour l'indicateur
            document.documentElement.style.setProperty('--scroll-progress', `${scrollProgress}%`);
            
            // Gestion de l'effet sur le header
            const header = this.el?.querySelector('.o_sticky_header');
            if (header) {
                if (scrollTop > 50) {
                    header.classList.add('o_header_scrolled');
                } else {
                    header.classList.remove('o_header_scrolled');
                }
            }
        };

        // Optimisation avec throttling
        this.throttledScrollHandler = this.throttle(this.updateScrollProgress, 16);
        scrollContainer.addEventListener('scroll', this.throttledScrollHandler, { passive: true });

        // Gestion du scroll horizontal des KPI
        this.initializeKPIScroll();
        
        // Gestion du redimensionnement
        this.resizeHandler = () => this.handleResize();
        window.addEventListener('resize', this.resizeHandler);

        // Initialisation
        this.updateScrollProgress();
        setTimeout(() => scrollContainer.scrollTop = 0, 100);
    }

    initializeKPIScroll() {
        const kpiContainer = this.el?.querySelector('.o_kpi_scroll_container');
        if (!kpiContainer) return;

        // Scroll horizontal avec molette sur desktop
        kpiContainer.addEventListener('wheel', (e) => {
            if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
            
            e.preventDefault();
            kpiContainer.scrollLeft += e.deltaY * 0.5; // Réduire la vitesse
        }, { passive: false });

        // Gestion tactile pour mobile
        this.setupTouchScroll(kpiContainer);
    }

    setupTouchScroll(container) {
        let startX = 0;
        let scrollLeft = 0;
        let isScrolling = false;

        container.addEventListener('touchstart', (e) => {
            startX = e.touches[0].pageX - container.offsetLeft;
            scrollLeft = container.scrollLeft;
            isScrolling = true;
            container.style.scrollBehavior = 'auto';
        }, { passive: true });

        container.addEventListener('touchmove', (e) => {
            if (!isScrolling) return;
            
            const x = e.touches[0].pageX - container.offsetLeft;
            const walk = (x - startX) * 1.5;
            container.scrollLeft = scrollLeft - walk;
        }, { passive: true });

        container.addEventListener('touchend', () => {
            isScrolling = false;
            container.style.scrollBehavior = 'smooth';
        }, { passive: true });
    }

    cleanupScrollFeatures() {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (scrollContainer && this.throttledScrollHandler) {
            scrollContainer.removeEventListener('scroll', this.throttledScrollHandler);
        }
        
        if (this.resizeHandler) {
            window.removeEventListener('resize', this.resizeHandler);
        }
    }

    handleResize() {
        // Redimensionner les graphiques
        clearTimeout(this.resizeTimeout);
        this.resizeTimeout = setTimeout(() => {
            const charts = this.el?.querySelectorAll('.chart-container canvas');
            charts?.forEach(canvas => {
                const chartInstance = Chart.getChart(canvas);
                if (chartInstance) {
                    chartInstance.resize();
                }
            });
        }, 250);
    }

    // Fonction utilitaire de throttling
    throttle(func, limit) {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }

    // =================== NAVIGATION ===================

    scrollToTop() {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (scrollContainer) {
            scrollContainer.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        }
    }

    scrollToSection(sectionClass) {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        const section = scrollContainer?.querySelector(`.${sectionClass}`);
        
        if (scrollContainer && section) {
            const headerHeight = this.el?.querySelector('.o_sticky_header')?.offsetHeight || 80;
            const sectionTop = section.offsetTop - headerHeight - 20;
            scrollContainer.scrollTo({
                top: Math.max(0, sectionTop),
                behavior: 'smooth'
            });
        }
    }

    addKeyboardListeners() {
        this.keyDownHandler = (event) => {
            // Ignorer si focus sur un input
            if (['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target.tagName)) {
                return;
            }

            const scrollContainer = this.el?.querySelector('.o_dashboard_content');
            if (!scrollContainer) return;

            switch (event.key) {
                case 'Home':
                    event.preventDefault();
                    this.scrollToTop();
                    break;
                case 'End':
                    event.preventDefault();
                    scrollContainer.scrollTo({
                        top: scrollContainer.scrollHeight,
                        behavior: 'smooth'
                    });
                    break;
                case 'PageUp':
                    event.preventDefault();
                    scrollContainer.scrollBy({
                        top: -scrollContainer.clientHeight * 0.8,
                        behavior: 'smooth'
                    });
                    break;
                case 'PageDown':
                    event.preventDefault();
                    scrollContainer.scrollBy({
                        top: scrollContainer.clientHeight * 0.8,
                        behavior: 'smooth'
                    });
                    break;
                case 'ArrowUp':
                    if (event.ctrlKey) {
                        event.preventDefault();
                        scrollContainer.scrollBy({ top: -100, behavior: 'smooth' });
                    }
                    break;
                case 'ArrowDown':
                    if (event.ctrlKey) {
                        event.preventDefault();
                        scrollContainer.scrollBy({ top: 100, behavior: 'smooth' });
                    }
                    break;
                case 'r':
                    if (event.ctrlKey || event.metaKey) {
                        event.preventDefault();
                        this.refreshDashboard();
                    }
                    break;
            }
        };

        document.addEventListener('keydown', this.keyDownHandler);
    }

    removeKeyboardListeners() {
        if (this.keyDownHandler) {
            document.removeEventListener('keydown', this.keyDownHandler);
        }
    }

    // =================== MÉTHODES DASHBOARD ===================

    async onPeriodChange(event) {
        const newPeriod = event.target.value;
        if (newPeriod !== this.state.period) {
            this.state.period = newPeriod;
            await this.loadDashboardData();
        }
    }

    async refreshDashboard() {
        try {
            await this.loadDashboardData();
            this.notification.add("Données actualisées", { 
                type: "success",
                sticky: false 
            });
        } catch (error) {
            this.notification.add("Erreur lors de l'actualisation", { 
                type: "danger" 
            });
        }
    }

    // =================== EXPORT PDF ===================

    // async exportDashboardPDF() {
    //     try {
    //         this.state.loading = true;
            
    //         // Appel au serveur pour générer le PDF
    //         const action = await this.orm.call(
    //             "activity.financial",
    //             "export_dashboard_pdf",
    //             [],
    //             {
    //                 period: this.state.period
    //             }
    //         );
            
    //         // Ouvrir le PDF dans un nouvel onglet
    //         if (action && action.url) {
    //             window.open(action.url, '_blank');
    //         }
            
    //         this.notification.add(
    //             "Export PDF généré avec succès",
    //             { type: "success", sticky: false }
    //         );
            
    //     } catch (error) {
    //         console.error("Erreur lors de l'export PDF:", error);
    //         this.notification.add(
    //             "Erreur lors de l'export PDF: " + (error.message || "Erreur inconnue"),
    //             { type: "danger" }
    //         );
    //     } finally {
    //         this.state.loading = false;
    //     }
    // }

    // =================== EXPORT EXCEL ===================

    // async exportDashboardExcel() {
    //     try {
    //         this.state.loading = true;
            
    //         // Appel au serveur pour générer le Excel
    //         const action = await this.orm.call(
    //             "activity.financial",
    //             "export_dashboard_excel",
    //             [],
    //             {
    //                 period: this.state.period
    //             }
    //         );
            
    //         // Télécharger le fichier Excel
    //         if (action && action.url) {
    //             window.open(action.url, '_blank');
    //         }
            
    //         this.notification.add(
    //             "Export Excel généré avec succès",
    //             { type: "success", sticky: false }
    //         );
            
    //     } catch (error) {
    //         console.error("Erreur lors de l'export Excel:", error);
    //         this.notification.add(
    //             "Erreur lors de l'export Excel: " + (error.message || "Erreur inconnue"),
    //             { type: "danger" }
    //         );
    //     } finally {
    //         this.state.loading = false;
    //     }
    // }

    openActivities() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Activités Financières',
            res_model: 'activity.financial',
            view_mode: 'list,form',
            views: [[false, 'list'], [false, 'form']],
            target: 'current',
        });
    }

    // =================== GETTERS ===================

    get periodOptions() {
        return [
            { value: 'current_month', label: 'Ce mois' },
            { value: 'current_quarter', label: 'Ce trimestre' },
            { value: 'current_year', label: 'Cette année' },
            { value: 'all', label: 'Toutes les données' }
        ];
    }

    get formattedKPIs() {
        const kpis = this.state.data.kpis || {};
        const currency = this.state.data.currency_symbol || "CFA";
        
        return {
            totalActivities: {
                value: kpis.total_activities || 0,
                label: "Total Activités",
                icon: "fa-tasks",
                color: "primary",
                type: "number"
            },
            activeActivities: {
                value: kpis.active_activities || 0,
                label: "Activités Actives",
                icon: "fa-play-circle",
                color: "success",
                type: "number"
            },
            totalRevenue: {
                value: kpis.total_revenue || 0,
                label: "Revenus Totaux",
                icon: "fa-arrow-up",
                color: "success",
                type: "currency",
                currency: currency
            },
            totalExpense: {
                value: kpis.total_expense || 0,
                label: "Dépenses Totales", 
                icon: "fa-arrow-down",
                color: "danger",
                type: "currency",
                currency: currency
            },
            netResult: {
                value: kpis.net_result || 0,
                label: "Résultat Net",
                icon: "fa-line-chart",
                color: (kpis.net_result || 0) >= 0 ? "success" : "danger",
                type: "currency",
                currency: currency
            },
            budgetUsage: {
                value: kpis.budget_usage || 0,
                label: "Utilisation Budget",
                icon: "fa-calculator",
                color: (kpis.budget_usage || 0) > 100 ? "danger" : 
                       (kpis.budget_usage || 0) > 80 ? "warning" : "info",
                type: "percentage"
            }
        };
    }

    // =================== MÉTHODES UTILITAIRES ===================

    formatCurrency(amount, currency = "CFA") {
        try {
            const currencyCode = currency === 'CFA' ? 'XOF' : 'EUR';
            return new Intl.NumberFormat('fr-FR', {
                style: 'currency',
                currency: currencyCode,
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            }).format(amount || 0);
        } catch (error) {
            return `${amount || 0} ${currency}`;
        }
    }

    formatNumber(number) {
        try {
            return new Intl.NumberFormat('fr-FR').format(number || 0);
        } catch (error) {
            return (number || 0).toString();
        }
    }

    // Navigation directe vers les sections
    goToKPIs() {
        this.scrollToSection('o_kpi_scroll_container');
    }

    goToCharts() {
        this.scrollToSection('o_charts_section');
    }

    goToAlerts() {
        this.scrollToSection('o_alerts_card');
    }

    // Méthodes de scroll avancées
    smoothScrollTo(targetPosition, duration = 500) {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (!scrollContainer) return;

        const startPosition = scrollContainer.scrollTop;
        const distance = targetPosition - startPosition;
        let startTime = null;

        const animateScroll = (currentTime) => {
            if (startTime === null) startTime = currentTime;
            const timeElapsed = currentTime - startTime;
            const progress = Math.min(timeElapsed / duration, 1);
            
            // Fonction d'easing (ease-out-cubic)
            const easedProgress = 1 - Math.pow(1 - progress, 3);
            
            scrollContainer.scrollTop = startPosition + distance * easedProgress;
            
            if (timeElapsed < duration) {
                requestAnimationFrame(animateScroll);
            }
        };

        requestAnimationFrame(animateScroll);
    }

    scrollToNextSection() {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (!scrollContainer) return;

        const sections = scrollContainer.querySelectorAll('.card, .row');
        const currentScrollTop = scrollContainer.scrollTop;
        const headerHeight = this.el?.querySelector('.o_sticky_header')?.offsetHeight || 80;

        for (let section of sections) {
            const sectionTop = section.offsetTop - headerHeight - 20;
            if (sectionTop > currentScrollTop + 50) {
                this.smoothScrollTo(sectionTop);
                break;
            }
        }
    }

    scrollToPreviousSection() {
        const scrollContainer = this.el?.querySelector('.o_dashboard_content');
        if (!scrollContainer) return;

        const sections = Array.from(scrollContainer.querySelectorAll('.card, .row')).reverse();
        const currentScrollTop = scrollContainer.scrollTop;
        const headerHeight = this.el?.querySelector('.o_sticky_header')?.offsetHeight || 80;

        for (let section of sections) {
            const sectionTop = section.offsetTop - headerHeight - 20;
            if (sectionTop < currentScrollTop - 50) {
                this.smoothScrollTo(sectionTop);
                break;
            }
        }
    }

    // =================== GESTION DES ERREURS ===================

    handleError(error, context = '') {
        _logger.error(`Erreur dashboard ${context}: ${error}`);
        this.state.error = error.message || `Erreur ${context}`;
        this.notification.add(
            `Erreur ${context}: ${error.message}`,
            { type: "danger" }
        );
    }

    // =================== ACTIONS RAPIDES ===================

    async quickRefresh() {
        this.state.loading = true;
        try {
            await this.loadDashboardData();
        } finally {
            this.state.loading = false;
        }
    }

    toggleFullscreen() {
        const dashboardEl = this.el?.querySelector('.o_activity_dashboard');
        if (!dashboardEl) return;

        if (!document.fullscreenElement) {
            dashboardEl.requestFullscreen?.();
        } else {
            document.exitFullscreen?.();
        }
    }



































    // =================== GESTION DES EXPORTS ===================

    async showExportModal() {
        const modalComponent = new DashboardExportModal(
            null, 
            { 
                period: this.state.period,
                onClose: () => this.closeExportModal()
            }
        );
        
        // Afficher la modal
        this.state.showExportModal = true;
        this.exportModalComponent = modalComponent;
    }

    closeExportModal() {
        this.state.showExportModal = false;
        if (this.exportModalComponent) {
            this.exportModalComponent.destroy();
            this.exportModalComponent = null;
        }
    }

    async exportDashboardPDF() {
        try {
            this.state.loading = true;
            
            // Vérifier les dépendances
            const dependencies = await this.orm.call(
                "activity.financial",
                "check_export_dependencies",
                []
            );
            
            if (!dependencies.available) {
                this.notification.add(
                    "Bibliothèques manquantes pour l'export PDF. Consultez les logs pour plus d'informations.",
                    { type: "warning", sticky: true }
                );
                return;
            }
            
            const action = await this.orm.call(
                "activity.financial",
                "export_dashboard_pdf",
                [],
                { period: this.state.period }
            );
            
            if (action && action.url) {
                window.open(action.url, '_blank');
                this.notification.add(
                    "Export PDF généré avec succès",
                    { type: "success", sticky: false }
                );
            }
            
        } catch (error) {
            console.error("Erreur lors de l'export PDF:", error);
            
            // Messages d'erreur spécifiques
            let errorMessage = "Erreur lors de l'export PDF";
            if (error.message.includes("reportlab")) {
                errorMessage = "Bibliothèque ReportLab manquante. Installez avec: pip install reportlab";
            } else if (error.message.includes("Données incomplètes")) {
                errorMessage = "Données insuffisantes pour générer le rapport";
            }
            
            this.notification.add(errorMessage, { type: "danger", sticky: true });
        } finally {
            this.state.loading = false;
        }
    }

    async exportDashboardExcel() {
        try {
            this.state.loading = true;
            
            // Vérifier les dépendances
            const dependencies = await this.orm.call(
                "activity.financial",
                "check_export_dependencies",
                []
            );
            
            if (!dependencies.available) {
                this.notification.add(
                    "Bibliothèques manquantes pour l'export Excel. Consultez les logs pour plus d'informations.",
                    { type: "warning", sticky: true }
                );
                return;
            }
            
            const action = await this.orm.call(
                "activity.financial",
                "export_dashboard_excel",
                [],
                { period: this.state.period }
            );
            
            if (action && action.url) {
                window.open(action.url, '_blank');
                this.notification.add(
                    "Export Excel généré avec succès",
                    { type: "success", sticky: false }
                );
            }
            
        } catch (error) {
            console.error("Erreur lors de l'export Excel:", error);
            
            let errorMessage = "Erreur lors de l'export Excel";
            if (error.message.includes("xlsxwriter")) {
                errorMessage = "Bibliothèque XlsxWriter manquante. Installez avec: pip install xlsxwriter";
            } else if (error.message.includes("Données incomplètes")) {
                errorMessage = "Données insuffisantes pour générer le fichier";
            }
            
            this.notification.add(errorMessage, { type: "danger", sticky: true });
        } finally {
            this.state.loading = false;
        }
    }

    async exportDashboardCSV() {
        try {
            this.state.loading = true;
            
            const action = await this.orm.call(
                "activity.financial",
                "export_dashboard_csv",
                [],
                { period: this.state.period }
            );
            
            if (action && action.url) {
                window.open(action.url, '_blank');
                this.notification.add(
                    "Export CSV généré avec succès",
                    { type: "success", sticky: false }
                );
            }
            
        } catch (error) {
            console.error("Erreur lors de l'export CSV:", error);
            this.notification.add(
                "Erreur lors de l'export CSV: " + (error.message || "Erreur inconnue"),
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    async exportDashboardJSON() {
        try {
            this.state.loading = true;
            
            const action = await this.orm.call(
                "activity.financial",
                "export_dashboard_json",
                [],
                { period: this.state.period }
            );
            
            if (action && action.url) {
                window.open(action.url, '_blank');
                this.notification.add(
                    "Export JSON généré avec succès",
                    { type: "success", sticky: false }
                );
            }
            
        } catch (error) {
            console.error("Erreur lors de l'export JSON:", error);
            this.notification.add(
                "Erreur lors de l'export JSON: " + (error.message || "Erreur inconnue"),
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    // =================== GESTION DES APERÇUS ===================

    async showExportPreview(formatType) {
        try {
            this.state.loading = true;
            
            const preview = await this.orm.call(
                "activity.financial",
                "generate_export_preview",
                [],
                {
                    format_type: formatType,
                    period: this.state.period
                }
            );
            
            // Afficher l'aperçu dans une modal
            this.displayPreviewModal(preview, formatType);
            
        } catch (error) {
            console.error("Erreur lors de la génération de l'aperçu:", error);
            this.notification.add(
                "Impossible de générer l'aperçu: " + error.message,
                { type: "warning" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    displayPreviewModal(preview, formatType) {
        // Créer et afficher une modal avec les informations de prévisualisation
        const previewContent = `
            <div class="export-preview">
                <h5>Aperçu de l'export ${preview.format}</h5>
                <div class="row">
                    <div class="col-md-6">
                        <strong>Période:</strong> ${preview.period}<br>
                        <strong>Nombre d'activités:</strong> ${preview.activities_count}<br>
                        <strong>Nombre de graphiques:</strong> ${preview.charts_count}<br>
                        <strong>Nombre d'alertes:</strong> ${preview.alerts_count}
                    </div>
                    <div class="col-md-6">
                        <strong>Taille estimée:</strong> ${preview.estimated_size}<br>
                        <strong>Total revenus:</strong> ${this.formatCurrency(preview.total_revenue)}<br>
                        <strong>Total dépenses:</strong> ${this.formatCurrency(preview.total_expense)}<br>
                        <strong>Résultat net:</strong> ${this.formatCurrency(preview.net_result)}
                    </div>
                </div>
            </div>
        `;
        
        // Note: Dans un vrai environnement Odoo, utiliser le service modal
        console.log("Aperçu de l'export:", preview);
    }

    // =================== VALIDATION DES EXPORTS ===================

    validateExportData() {
        const kpis = this.state.data.kpis || {};
        
        // Vérifications de base
        const hasActivities = (kpis.total_activities || 0) > 0;
        const hasFinancialData = (kpis.total_revenue || 0) > 0 || (kpis.total_expense || 0) > 0;
        
        if (!hasActivities) {
            this.notification.add(
                "Aucune activité à exporter pour cette période",
                { type: "warning" }
            );
            return false;
        }
        
        if (!hasFinancialData) {
            this.notification.add(
                "Aucune donnée financière disponible pour cette période",
                { type: "info" }
            );
            // Permettre l'export même sans données financières
        }
        
        return true;
    }

    // =================== GESTION DES ERREURS AVANCÉE ===================

    handleExportError(error, formatType) {
        let userMessage = "Erreur lors de l'export";
        let actionMessage = null;
        
        // Classification des erreurs
        if (error.message.includes("reportlab") || error.message.includes("ReportLab")) {
            userMessage = "Export PDF impossible - bibliothèque manquante";
            actionMessage = "Installez ReportLab avec: pip install reportlab";
        } else if (error.message.includes("xlsxwriter") || error.message.includes("XlsxWriter")) {
            userMessage = "Export Excel impossible - bibliothèque manquante";
            actionMessage = "Installez XlsxWriter avec: pip install xlsxwriter";
        } else if (error.message.includes("Données incomplètes")) {
            userMessage = "Données insuffisantes pour l'export";
            actionMessage = "Vérifiez que des activités existent pour cette période";
        } else if (error.message.includes("Permission")) {
            userMessage = "Droits insuffisants pour l'export";
            actionMessage = "Contactez votre administrateur système";
        } else if (error.message.includes("disk") || error.message.includes("space")) {
            userMessage = "Espace disque insuffisant";
            actionMessage = "Libérez de l'espace ou contactez l'administrateur";
        }
        
        // Notification principale
        this.notification.add(userMessage, { 
            type: "danger", 
            sticky: true 
        });
        
        // Action recommandée si disponible
        if (actionMessage) {
            setTimeout(() => {
                this.notification.add(actionMessage, { 
                    type: "info", 
                    sticky: true 
                });
            }, 1000);
        }
        
        // Log pour débogage
        console.error(`Export ${formatType} failed:`, {
            error: error.message,
            stack: error.stack,
            period: this.state.period,
            timestamp: new Date().toISOString()
        });
    }

    // =================== INDICATEURS DE PROGRESSION ===================

    showExportProgress(formatType) {
        // Afficher une barre de progression pendant l'export
        const progressSteps = {
            'pdf': [
                'Récupération des données...',
                'Génération du rapport...',
                'Création des tableaux...',
                'Finalisation du PDF...'
            ],
            'excel': [
                'Récupération des données...',
                'Création des feuilles...',
                'Génération des graphiques...',
                'Finalisation du fichier...'
            ],
            'json': [
                'Collecte des données...',
                'Formatage JSON...',
                'Compression des données...'
            ],
            'csv': [
                'Extraction des données...',
                'Formatage CSV...'
            ]
        };
        
        const steps = progressSteps[formatType] || ['Génération en cours...'];
        let currentStep = 0;
        
        // Simuler la progression
        const progressInterval = setInterval(() => {
            if (currentStep < steps.length) {
                this.updateProgressMessage(steps[currentStep]);
                currentStep++;
            } else {
                clearInterval(progressInterval);
            }
        }, 800);
        
        // Nettoyer l'intervalle après 10 secondes max
        setTimeout(() => {
            clearInterval(progressInterval);
        }, 10000);
        
        return progressInterval;
    }

    updateProgressMessage(message) {
        // Dans un vrai environnement Odoo, mettre à jour l'UI de progression
        console.log("Progress:", message);
    }

    // =================== RACCOURCIS CLAVIER ===================

    addExportKeyboardShortcuts() {
        const exportShortcuts = {
            'ctrl+shift+p': () => this.exportDashboardPDF(),
            'ctrl+shift+e': () => this.exportDashboardExcel(),
            'ctrl+shift+c': () => this.exportDashboardCSV(),
            'ctrl+shift+j': () => this.exportDashboardJSON(),
            'ctrl+shift+m': () => this.showExportModal()
        };
        
        this.exportKeyHandler = (event) => {
            const key = this.getKeyCombo(event);
            const action = exportShortcuts[key];
            
            if (action && !this.state.loading) {
                event.preventDefault();
                action();
            }
        };
        
        document.addEventListener('keydown', this.exportKeyHandler);
    }

    removeExportKeyboardShortcuts() {
        if (this.exportKeyHandler) {
            document.removeEventListener('keydown', this.exportKeyHandler);
        }
    }

    getKeyCombo(event) {
        const parts = [];
        if (event.ctrlKey) parts.push('ctrl');
        if (event.shiftKey) parts.push('shift');
        if (event.altKey) parts.push('alt');
        parts.push(event.key.toLowerCase());
        return parts.join('+');
    }

    // =================== GESTION DES FORMATS ===================

    async checkFormatAvailability(formatType) {
        try {
            const dependencies = await this.orm.call(
                "activity.financial",
                "check_export_dependencies",
                []
            );
            
            if (formatType === 'pdf' && !dependencies.available) {
                return { available: false, reason: "ReportLab non installé" };
            }
            
            if (formatType === 'excel' && !dependencies.available) {
                return { available: false, reason: "XlsxWriter non installé" };
            }
            
            return { available: true };
            
        } catch (error) {
            return { available: false, reason: error.message };
        }
    }

    getFormatIcon(formatType) {
        const icons = {
            'pdf': 'fa-file-pdf-o text-danger',
            'excel': 'fa-file-excel-o text-success', 
            'csv': 'fa-file-text-o text-primary',
            'json': 'fa-code text-info'
        };
        return icons[formatType] || 'fa-file-o';
    }

    getFormatDescription(formatType) {
        const descriptions = {
            'pdf': 'Rapport formaté avec graphiques et analyses détaillées',
            'excel': 'Données structurées avec graphiques Excel intégrés',
            'csv': 'Données tabulaires simples pour traitement externe',
            'json': 'Données brutes complètes au format JSON'
        };
        return descriptions[formatType] || 'Format d\'export';
    }

    // =================== FEEDBACK UTILISATEUR ===================

    showExportSuccess(formatType, filename) {
        this.notification.add(
            `Export ${formatType.toUpperCase()} réussi`,
            { 
                type: "success",
                sticky: false,
                buttons: [{
                    name: "Voir les téléchargements",
                    onClick: () => this.openDownloadsFolder()
                }]
            }
        );
    }

    openDownloadsFolder() {
        // Tenter d'ouvrir le dossier de téléchargements
        try {
            // Note: Ceci ne fonctionne que dans certains navigateurs
            if (navigator.userAgent.includes('Chrome')) {
                window.open('chrome://downloads/', '_blank');
            } else if (navigator.userAgent.includes('Firefox')) {
                window.open('about:downloads', '_blank');
            }
        } catch (error) {
            console.log("Impossible d'ouvrir le dossier de téléchargements");
        }
    }

    // =================== CACHE DES EXPORTS ===================

    getCacheKey(formatType, period) {
        return `export_${formatType}_${period}_${this.state.data.last_update}`;
    }

    async getCachedExport(formatType, period) {
        const cacheKey = this.getCacheKey(formatType, period);
        
        try {
            // Vérifier si un export récent existe
            const cached = await this.orm.call(
                "ir.attachment",
                "search_read",
                [[
                    ['name', 'like', `dashboard_activites_${period}`],
                    ['name', 'like', `.${formatType === 'excel' ? 'xlsx' : formatType}`],
                    ['create_date', '>=', (new Date(Date.now() - 30*60*1000)).toISOString()]
                ]],
                ['id', 'name', 'create_date']
            );
            
            if (cached && cached.length > 0) {
                const mostRecent = cached.sort((a, b) => 
                    new Date(b.create_date) - new Date(a.create_date)
                )[0];
                
                return {
                    available: true,
                    attachment_id: mostRecent.id,
                    filename: mostRecent.name,
                    created: mostRecent.create_date
                };
            }
            
        } catch (error) {
            console.log("Erreur lors de la vérification du cache:", error);
        }
        
        return { available: false };
    }

    async promptUseCachedExport(cachedInfo, formatType) {
        // Dans un vrai environnement, utiliser le service de dialogue
        const useCache = confirm(
            `Un export ${formatType.toUpperCase()} récent existe (${cachedInfo.filename}).\n` +
            `Voulez-vous le télécharger au lieu de générer un nouveau fichier?`
        );
        
        if (useCache) {
            const url = `/web/content/${cachedInfo.attachment_id}?download=true`;
            window.open(url, '_blank');
            this.notification.add(
                "Export récupéré depuis le cache",
                { type: "info" }
            );
            return true;
        }
        
        return false;
    }

    // =================== EXPORT OPTIMISÉ ===================

    async optimizedExport(formatType) {
        // Vérifier le cache en premier
        const cached = await this.getCachedExport(formatType, this.state.period);
        
        if (cached.available) {
            const useCache = await this.promptUseCachedExport(cached, formatType);
            if (useCache) return;
        }
        
        // Valider les données
        if (!this.validateExportData()) {
            return;
        }
        
        // Vérifier la disponibilité du format
        const availability = await this.checkFormatAvailability(formatType);
        if (!availability.available) {
            this.notification.add(
                `Export ${formatType.toUpperCase()} non disponible: ${availability.reason}`,
                { type: "warning", sticky: true }
            );
            return;
        }
        
        // Démarrer l'export avec indicateur de progression
        const progressInterval = this.showExportProgress(formatType);
        
        try {
            // Effectuer l'export selon le type
            switch (formatType) {
                case 'pdf':
                    await this.exportDashboardPDF();
                    break;
                case 'excel':
                    await this.exportDashboardExcel();
                    break;
                case 'csv':
                    await this.exportDashboardCSV();
                    break;
                case 'json':
                    await this.exportDashboardJSON();
                    break;
                default:
                    throw new Error(`Format non supporté: ${formatType}`);
            }
            
        } finally {
            clearInterval(progressInterval);
        }
    }

    // =================== MÉTHODES UTILITAIRES ===================

    getExportStats() {
        const kpis = this.state.data.kpis || {};
        
        return {
            hasData: (kpis.total_activities || 0) > 0,
            hasRevenue: (kpis.total_revenue || 0) > 0,
            hasExpenses: (kpis.total_expense || 0) > 0,
            hasBudget: (kpis.total_budget || 0) > 0,
            dataQuality: this.assessDataQuality()
        };
    }

    assessDataQuality() {
        const kpis = this.state.data.kpis || {};
        const charts = this.state.data.charts || {};
        
        let score = 0;
        let maxScore = 0;
        
        // Activités
        maxScore += 20;
        if (kpis.total_activities > 0) score += 20;
        
        // Données financières
        maxScore += 30;
        if (kpis.total_revenue > 0) score += 15;
        if (kpis.total_expense > 0) score += 15;
        
        // Graphiques
        maxScore += 30;
        Object.values(charts).forEach(chart => {
            if (chart.labels && chart.labels.length > 0) score += 6;
        });
        
        // Budget
        maxScore += 20;
        if (kpis.total_budget > 0) score += 20;
        
        return {
            score: score,
            maxScore: maxScore,
            percentage: Math.round((score / maxScore) * 100),
            level: score / maxScore > 0.8 ? 'excellent' : 
                   score / maxScore > 0.6 ? 'good' : 
                   score / maxScore > 0.4 ? 'fair' : 'poor'
        };
    }

    // =================== INTÉGRATION AVEC LE COMPOSANT PRINCIPAL ===================

    enhanceExportFeatures() {
        // Ajouter les raccourcis clavier
        this.addExportKeyboardShortcuts();
        
        // Vérifier périodiquement les dépendances
        this.dependencyCheckInterval = setInterval(async () => {
            await this.checkFormatAvailability('pdf');
            await this.checkFormatAvailability('excel');
        }, 300000); // Vérifier toutes les 5 minutes
    }

    cleanupExportFeatures() {
        // Nettoyer les raccourcis clavier
        this.removeExportKeyboardShortcuts();
        
        // Nettoyer les intervalles
        if (this.dependencyCheckInterval) {
            clearInterval(this.dependencyCheckInterval);
        }
    }
}

// Enregistrement du composant dans le registre Odoo
registry.category("actions").add("activity_financial_dashboard", ActivityFinancialDashboard);