# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ErrorProbabilityAction(models.Model):
    _name = 'error.probability.action'
    _description = 'Action - Probabilité d\'Erreur'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Nom de l\'action', required=True, tracking=True)
    code = fields.Char(string='Code unique', required=True, tracking=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Actif', default=True, tracking=True)

    # Allowed users/groups
    user_ids = fields.Many2many('error.probability.user', string='Utilisateurs autorisés')

    # Risk configuration
    base_complexity = fields.Float(string='Complexité de base', default=0.5,
                                    help='Risque de base de l\'action (0.0 à 1.0)')
    requires_validation = fields.Boolean(string='Nécessite validation', default=True)
    risk_threshold = fields.Float(string='Seuil de validation', default=0.65,
                                   help='Score au-dessus duquel une validation est requise')
    blocking_threshold = fields.Float(string='Seuil de blocage', default=0.85,
                                       help='Score au-dessus duquel l\'action est bloquée')

    # Statistics
    execution_count = fields.Integer(string='Nb exécutions', default=0, readonly=True)
    error_count = fields.Integer(string='Nb erreurs', default=0, readonly=True)
    error_rate = fields.Float(string='Taux d\'erreur (%)', compute='_compute_error_rate', store=True)

    execution_ids = fields.One2many('error.probability.execution', 'action_id', string='Exécutions')

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'Le code de l\'action doit être unique.'),
    ]

    @api.depends('error_count', 'execution_count')
    def _compute_error_rate(self):
        for rec in self:
            if rec.execution_count > 0:
                rec.error_rate = (rec.error_count / rec.execution_count) * 100
            else:
                rec.error_rate = 0.0

    @api.constrains('base_complexity', 'risk_threshold', 'blocking_threshold')
    def _check_thresholds(self):
        for rec in self:
            if not (0.0 <= rec.base_complexity <= 1.0):
                raise models.ValidationError('La complexité de base doit être entre 0.0 et 1.0')
            if not (0.0 <= rec.risk_threshold <= 1.0):
                raise models.ValidationError('Le seuil de validation doit être entre 0.0 et 1.0')
            if not (0.0 <= rec.blocking_threshold <= 1.0):
                raise models.ValidationError('Le seuil de blocage doit être entre 0.0 et 1.0')
            if rec.risk_threshold >= rec.blocking_threshold:
                raise models.ValidationError('Le seuil de validation doit être inférieur au seuil de blocage')
