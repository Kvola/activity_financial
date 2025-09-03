from . import models
from . import controller
from . import wizard

def pre_init_check(cr):
    """Vérifications avant installation"""
    import logging
    _logger = logging.getLogger(__name__)
    
    try:
        import reportlab
        _logger.info("ReportLab détecté: %s", reportlab.Version)
    except ImportError:
        _logger.warning("ReportLab non installé. Installez avec: pip install reportlab")
    
    try:
        import xlsxwriter
        _logger.info("xlsxwriter détecté: %s", xlsxwriter.__version__)
    except ImportError:
        _logger.warning("xlsxwriter non installé. Installez avec: pip install xlsxwriter")

def post_init_setup(cr, registry):
    """Configuration après installation"""
    import logging
    from odoo import api, SUPERUSER_ID
    
    _logger = logging.getLogger(__name__)
    
    with api.Environment.manage():
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Créer des paramètres système par défaut
        config_params = [
            ('budget_analysis.default_variance_threshold', '10.0'),
            ('budget_analysis.max_analysis_period_days', '730'),
            ('budget_analysis.default_chart_style', 'mixed'),
            ('budget_analysis.enable_forecasting', 'True'),
        ]
        
        for key, value in config_params:
            existing = env['ir.config_parameter'].search([('key', '=', key)])
            if not existing:
                env['ir.config_parameter'].create({'key': key, 'value': value})
                _logger.info(f"Paramètre créé: {key} = {value}")
        
        _logger.info("Installation de l'Assistant d'Analyse Budgétaire terminée avec succès")