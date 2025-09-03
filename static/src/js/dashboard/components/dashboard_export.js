/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

// Composant pour la modal d'export
export class DashboardExportModal extends Component {
    static template = "activity_financial.ExportModal";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        
        this.state = useState({
            formats: [],
            selectedFormat: 'json',
            loading: false,
            preview: null,
            showPreview: false
        });

        onWillStart(async () => {
            await this.loadExportFormats();
        });
    }

    async loadExportFormats() {
        try {
            this.state.formats = await this.orm.call(
                "activity.financial",
                "get_export_formats",
                []
            );
            
            // Sélectionner le premier format disponible
            const availableFormat = this.state.formats.find(f => f.available);
            if (availableFormat) {
                this.state.selectedFormat = availableFormat.key;
            }
        } catch (error) {
            console.error("Erreur lors du chargement des formats:", error);
            this.notification.add("Erreur lors du chargement des formats d'export", { type: "danger" });
        }
    }

    async generatePreview() {
        if (!this.state.selectedFormat) return;
        
        try {
            this.state.loading = true;
            
            const preview = await this.orm.call(
                "activity.financial",
                "generate_export_preview",
                [],
                {
                    format_type: this.state.selectedFormat,
                    period: this.props.period
                }
            );
            
            this.state.preview = preview;
            this.state.showPreview = true;
            
        } catch (error) {
            console.error("Erreur lors de la génération de l'aperçu:", error);
            this.notification.add("Erreur lors de la génération de l'aperçu", { type: "danger" });
        } finally {
            this.state.loading = false;
        }
    }

    async performExport() {
        if (!this.state.selectedFormat) return;
        
        try {
            this.state.loading = true;
            
            // Vérifier la disponibilité du format
            const format = this.state.formats.find(f => f.key === this.state.selectedFormat);
            if (!format || !format.available) {
                throw new Error(`Format ${this.state.selectedFormat} non disponible`);
            }
            
            const action = await this.orm.call(
                "activity.financial",
                "export_dashboard",
                [],
                {
                    format_type: this.state.selectedFormat,
                    period: this.props.period
                }
            );
            
            // Déclencher le téléchargement
            if (action && action.url) {
                window.open(action.url, '_blank');
                this.notification.add(
                    `Export ${format.name} généré avec succès`,
                    { type: "success", sticky: false }
                );
                this.props.onClose();
            }
            
        } catch (error) {
            console.error("Erreur lors de l'export:", error);
            this.notification.add(
                `Erreur lors de l'export: ${error.message}`,
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    onFormatChange(event) {
        this.state.selectedFormat = event.target.value;
        this.state.showPreview = false;
        this.state.preview = null;
    }

    get selectedFormatInfo() {
        return this.state.formats.find(f => f.key === this.state.selectedFormat);
    }

    formatFileSize(size) {
        return size || 'Non estimé';
    }

    formatCurrency(amount) {
        try {
            return new Intl.NumberFormat('fr-FR', {
                style: 'currency',
                currency: 'XOF',
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            }).format(amount || 0);
        } catch (error) {
            return `${amount || 0} CFA`;
        }
    }
}

// Template pour la modal d'export
export const ExportModalTemplate = `
<div class="modal fade" tabindex="-1" role="dialog">
    <div class="modal-dialog modal-lg" role="document">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">
                    <i class="fa fa-download me-2"/>
                    Exporter le Tableau de Bord
                </h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <div class="row">
                    <div class="col-md-6">
                        <h6>Choisir le format</h6>
                        <div class="list-group">
                            <t t-foreach="state.formats" t-as="format" t-key="format.key">
                                <div t-att-class="'list-group-item list-group-item-action ' + (format.available ? '' : 'disabled')"
                                     t-on-click="() => this.onFormatChange({target: {value: format.key}})">
                                    <div class="d-flex w-100 justify-content-between">
                                        <h6 class="mb-1">
                                            <i t-att-class="'fa ' + format.icon + ' me-2'"/>
                                            <t t-esc="format.name"/>
                                        </h6>
                                        <small t-if="!format.available" class="text-danger">
                                            Non disponible
                                        </small>
                                    </div>
                                    <p class="mb-1 small text-muted" t-esc="format.description"/>
                                </div>
                            </t>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div t-if="state.showPreview and state.preview" class="card">
                            <div class="card-header">
                                <h6 class="mb-0">Aperçu de l'export</h6>
                            </div>
                            <div class="card-body">
                                <div class="row g-2">
                                    <div class="col-6">
                                        <strong>Format:</strong> <t t-esc="state.preview.format"/>
                                    </div>
                                    <div class="col-6">
                                        <strong>Période:</strong> <t t-esc="state.preview.period"/>
                                    </div>
                                    <div class="col-6">
                                        <strong>Activités:</strong> <t t-esc="state.preview.activities_count"/>
                                    </div>
                                    <div class="col-6">
                                        <strong>Taille:</strong> <t t-esc="state.preview.estimated_size"/>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="mt-3">
                            <button class="btn btn-outline-info btn-sm w-100" 
                                    t-on-click="generatePreview"
                                    t-att-disabled="state.loading or !selectedFormatInfo.available">
                                <i class="fa fa-eye me-1"/>
                                Aperçu
                            </button>
                        </div>
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                    Annuler
                </button>
                <button type="button" class="btn btn-primary" 
                        t-on-click="performExport"
                        t-att-disabled="state.loading or !selectedFormatInfo.available">
                    <i t-if="state.loading" class="fa fa-spinner fa-spin me-1"/>
                    <i t-else="" class="fa fa-download me-1"/>
                    <t t-if="state.loading">Génération...</t>
                    <t t-else="">Exporter</t>
                </button>
            </div>
        </div>
    </div>
</div>
`;

// Utilitaires d'export
export const ExportUtils = {
    
    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    },
    
    getExportTimestamp() {
        return new Date().toISOString().replace(/[:.]/g, '-').split('T')[0];
    },
    
    sanitizeFilename(filename) {
        return filename.replace(/[^a-z0-9._-]/gi, '_').toLowerCase();
    },
    
    detectUserAgent() {
        const ua = navigator.userAgent;
        return {
            isMobile: /Android|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(ua),
            isChrome: ua.includes('Chrome'),
            isFirefox: ua.includes('Firefox'),
            isSafari: ua.includes('Safari') && !ua.includes('Chrome'),
            isEdge: ua.includes('Edge')
        };
    },
    
    async checkDiskSpace() {
        // Estimation approximative de l'espace disponible
        try {
            if ('storage' in navigator && 'estimate' in navigator.storage) {
                const estimate = await navigator.storage.estimate();
                return {
                    available: estimate.quota - estimate.usage,
                    total: estimate.quota,
                    used: estimate.usage
                };
            }
        } catch (error) {
            console.log("Impossible de vérifier l'espace disque");
        }
        
        return null;
    }
};