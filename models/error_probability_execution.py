# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions
from datetime import datetime, timedelta
import pytz
import logging

_logger = logging.getLogger(__name__)


class ErrorProbabilityExecution(models.Model):
    _name = 'error.probability.execution'
    _description = 'Exécution - Probabilité d\'Erreur'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char(string='Référence', readonly=True, default='Nouveau')
    user_id = fields.Many2one('error.probability.user', string='Utilisateur', required=True,
                               default=lambda self: self._default_user(), tracking=True)
    action_id = fields.Many2one('error.probability.action', string='Action', required=True, tracking=True)
    description = fields.Text(string='Description / Contexte')

    # Execution datetime
    execution_date = fields.Datetime(string='Date d\'exécution', default=fields.Datetime.now, readonly=True)

    # Context data (auto-computed or manual input)
    hour = fields.Integer(string='Heure', readonly=True)
    weekday = fields.Integer(string='Jour de semaine', readonly=True)
    actions_last_hour = fields.Integer(string='Actions dernière heure', readonly=True)
    minutes_since_break = fields.Integer(string='Minutes sans pause', default=0,
                                          help='Temps en minutes depuis la dernière pause')
    same_action_count = fields.Integer(string='Répétitions même action (1h)', readonly=True)

    # Score details
    base_complexity = fields.Float(string='Complexité de base', readonly=True)
    score_time_of_day = fields.Float(string='Score heure', readonly=True)
    score_day_of_week = fields.Float(string='Score jour', readonly=True)
    score_user_experience = fields.Float(string='Score expérience', readonly=True)
    score_error_history = fields.Float(string='Score historique erreurs', readonly=True)
    score_workload = fields.Float(string='Score charge', readonly=True)
    score_time_since_break = fields.Float(string='Score fatigue', readonly=True)
    score_repetition = fields.Float(string='Score répétition', readonly=True)
    total_score = fields.Float(string='Score total (%)', readonly=True, tracking=True)

    # Decision
    decision = fields.Selection([
        ('allowed', '✅ Autorisé'),
        ('validation_required', '⚠️ Validation requise'),
        ('blocked', '❌ Bloqué'),
    ], string='Décision', readonly=True, tracking=True)

    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('pending_validation', 'En attente de validation'),
        ('validated', 'Validé'),
        ('executed', 'Exécuté'),
        ('blocked', 'Bloqué'),
        ('error', 'Erreur signalée'),
    ], string='Statut', default='draft', tracking=True)

    # Validation
    validated_by = fields.Many2one('error.probability.user', string='Validé par', readonly=True)
    validation_date = fields.Datetime(string='Date de validation', readonly=True)

    # Outcome
    outcome = fields.Selection([
        ('success', 'Succès'),
        ('error', 'Erreur'),
    ], string='Résultat', tracking=True)

    # Score breakdown display
    score_breakdown = fields.Text(string='Détail du score', readonly=True)

    def _default_user(self):
        profile = self.env['error.probability.user'].search(
            [('user_id', '=', self.env.user.id)], limit=1)
        return profile.id if profile else False

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('error.probability.execution') or 'EXC/0001'
        rec = super().create(vals)
        rec._compute_context_data()
        rec._compute_risk_score()
        rec._apply_decision()
        return rec

    def _compute_context_data(self):
        """Auto-compute contextual data."""
        for rec in self:
            now = fields.Datetime.now()
            # Localize to user timezone
            tz = self.env.user.tz or 'UTC'
            user_tz = pytz.timezone(tz)
            local_now = pytz.utc.localize(now).astimezone(user_tz)

            rec.hour = local_now.hour
            rec.weekday = local_now.weekday()

            # Actions last hour
            one_hour_ago = now - timedelta(hours=1)
            rec.actions_last_hour = self.env['error.probability.execution'].search_count([
                ('user_id', '=', rec.user_id.id),
                ('execution_date', '>=', one_hour_ago),
                ('id', '!=', rec.id),
            ])

            # Same action count last hour
            rec.same_action_count = self.env['error.probability.execution'].search_count([
                ('user_id', '=', rec.user_id.id),
                ('action_id', '=', rec.action_id.id),
                ('execution_date', '>=', one_hour_ago),
                ('id', '!=', rec.id),
            ])

    def _get_context_data(self):
        """Build context_data dict for rule computation."""
        self.ensure_one()
        user = self.user_id

        # Recent history (30 days)
        thirty_days_ago = fields.Datetime.now() - timedelta(days=30)
        recent_execs = self.env['error.probability.execution'].search([
            ('user_id', '=', user.id),
            ('execution_date', '>=', thirty_days_ago),
            ('state', 'in', ['executed', 'error']),
            ('id', '!=', self.id),
        ])
        recent_total = len(recent_execs)
        recent_errors = len(recent_execs.filtered(lambda e: e.outcome == 'error'))

        return {
            'hour': self.hour,
            'weekday': self.weekday,
            'success_count': user.total_successes,
            'recent_error_count': recent_errors,
            'recent_total_count': recent_total,
            'actions_last_hour': self.actions_last_hour,
            'minutes_since_break': self.minutes_since_break,
            'same_action_count': self.same_action_count,
        }

    def _compute_risk_score(self):
        """Compute the total risk score using all active rules."""
        for rec in self:
            action = rec.action_id
            rec.base_complexity = action.base_complexity

            context_data = rec._get_context_data()
            rules = self.env['error.probability.rule'].search([('active', '=', True)])

            score = action.base_complexity
            breakdown_lines = [f"Complexité de base : {action.base_complexity:.2f}"]

            score_map = {
                'time_of_day': 'score_time_of_day',
                'day_of_week': 'score_day_of_week',
                'user_experience': 'score_user_experience',
                'error_history': 'score_error_history',
                'workload': 'score_workload',
                'time_since_break': 'score_time_since_break',
                'repetition': 'score_repetition',
            }

            rule_scores = {}
            for rule in rules:
                contribution = rule.compute_factor_value(context_data)
                rule_scores[rule.factor_type] = contribution
                score += contribution
                breakdown_lines.append(
                    f"{rule.name} [{rule.factor_type}] : +{contribution:.4f} (poids={rule.weight})"
                )

            # Cap at 1.0
            score = min(score, 1.0)

            rec.score_time_of_day = rule_scores.get('time_of_day', 0.0)
            rec.score_day_of_week = rule_scores.get('day_of_week', 0.0)
            rec.score_user_experience = rule_scores.get('user_experience', 0.0)
            rec.score_error_history = rule_scores.get('error_history', 0.0)
            rec.score_workload = rule_scores.get('workload', 0.0)
            rec.score_time_since_break = rule_scores.get('time_since_break', 0.0)
            rec.score_repetition = rule_scores.get('repetition', 0.0)
            rec.total_score = round(score * 100, 2)

            breakdown_lines.append(f"─────────────────────────")
            breakdown_lines.append(f"SCORE TOTAL : {rec.total_score:.2f}%")
            rec.score_breakdown = '\n'.join(breakdown_lines)

    def _apply_decision(self):
        """Apply the decision based on the computed score."""
        for rec in self:
            action = rec.action_id
            score = rec.total_score / 100.0

            if score > action.blocking_threshold:
                rec.decision = 'blocked'
                rec.state = 'blocked'
                rec.message_post(
                    body=f"❌ <b>ACTION BLOQUÉE</b> - Score: {rec.total_score:.1f}% > seuil {action.blocking_threshold*100:.0f}%"
                )
            elif score > action.risk_threshold and action.requires_validation:
                rec.decision = 'validation_required'
                rec.state = 'pending_validation'
                rec.message_post(
                    body=f"⚠️ <b>VALIDATION REQUISE</b> - Score: {rec.total_score:.1f}% > seuil {action.risk_threshold*100:.0f}%"
                )
            else:
                rec.decision = 'allowed'
                rec.state = 'executed'
                rec.message_post(
                    body=f"✅ <b>ACTION AUTORISÉE</b> - Score: {rec.total_score:.1f}%"
                )
                rec._update_user_stats(success=True)

    def action_validate_with_code(self, secret_code, validator_user_id=None):
        """Validate the execution using an admin's secret code."""
        self.ensure_one()
        if self.state != 'pending_validation':
            raise exceptions.UserError('Cette exécution n\'est pas en attente de validation.')

        # Find the validator
        if validator_user_id:
            validator = self.env['error.probability.user'].browse(validator_user_id)
        else:
            validator = self.env['error.probability.user'].search(
                [('user_id', '=', self.env.user.id)], limit=1)

        if not validator:
            raise exceptions.UserError('Validateur introuvable.')

        # Check role
        if validator.role not in ['admin', 'manager']:
            raise exceptions.UserError('Seul un administrateur ou manager peut valider.')

        # Verify secret code
        if not validator.verify_secret_code(secret_code):
            raise exceptions.UserError('Code secret incorrect.')

        self.write({
            'state': 'validated',
            'validated_by': validator.id,
            'validation_date': fields.Datetime.now(),
        })
        self.message_post(
            body=f"✅ Validé par {validator.name} le {fields.Datetime.now()}"
        )
        self._update_user_stats(success=True)
        return True

    def action_mark_as_executed(self):
        """Mark as executed after validation."""
        self.ensure_one()
        if self.state not in ['validated', 'allowed']:
            raise exceptions.UserError('L\'exécution doit être validée avant d\'être marquée comme exécutée.')
        self.state = 'executed'
        self.outcome = 'success'
        self._update_user_stats(success=True)

    def action_mark_as_error(self):
        """Mark this execution as an error."""
        self.ensure_one()
        self.write({'state': 'error', 'outcome': 'error'})
        self._update_user_stats(success=False)
        self.message_post(body="❌ Erreur signalée sur cette exécution.")

    def _update_user_stats(self, success=True):
        """Update user and action statistics."""
        self.ensure_one()
        user = self.user_id
        action = self.action_id

        user.total_executions += 1
        action.execution_count += 1

        if success:
            user.total_successes += 1
        else:
            user.total_errors += 1
            action.error_count += 1

    def action_open_validation_wizard(self):
        """Open the validation wizard."""
        self.ensure_one()
        return {
            'name': 'Validation par code secret',
            'type': 'ir.actions.act_window',
            'res_model': 'validation.code.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_execution_id': self.id},
        }

    @api.model
    def get_score_color(self, score):
        if score <= 65:
            return 'success'
        elif score <= 85:
            return 'warning'
        else:
            return 'danger'
