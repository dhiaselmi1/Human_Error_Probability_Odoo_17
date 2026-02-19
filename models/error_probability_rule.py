# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ErrorProbabilityRule(models.Model):
    _name = 'error.probability.rule'
    _description = 'Règle de Probabilité d\'Erreur'
    _order = 'sequence asc'

    name = fields.Char(string='Nom de la règle', required=True)
    sequence = fields.Integer(string='Séquence', default=10)
    active = fields.Boolean(string='Actif', default=True)
    factor_type = fields.Selection([
        ('time_of_day', 'Heure de la journée'),
        ('day_of_week', 'Jour de la semaine'),
        ('user_experience', 'Expérience utilisateur'),
        ('error_history', 'Historique des erreurs'),
        ('workload', 'Charge de travail'),
        ('time_since_break', 'Temps sans pause'),
        ('repetition', 'Répétition'),
    ], string='Type de facteur', required=True)
    weight = fields.Float(string='Poids', default=0.10,
                          help='Importance du facteur dans le score final (0.0 à 1.0)')
    description = fields.Text(string='Description')

    @api.constrains('weight')
    def _check_weight(self):
        for rec in self:
            if not (0.0 <= rec.weight <= 1.0):
                raise models.ValidationError('Le poids doit être compris entre 0.0 et 1.0')

    def compute_factor_value(self, context_data):
        """
        Compute the risk value (0.0 to 1.0) for this rule based on context_data.
        context_data is a dict with keys: hour, weekday, success_count, error_count,
        total_count, actions_last_hour, minutes_since_break, same_action_count
        """
        self.ensure_one()
        factor_type = self.factor_type
        value = 0.0

        if factor_type == 'time_of_day':
            hour = context_data.get('hour', 10)
            if hour == 3:
                value = 1.0
            elif 22 <= hour or hour <= 4:
                value = 0.8
            elif 18 <= hour <= 21:
                value = 0.4
            elif 12 <= hour <= 14:
                value = 0.3
            elif 9 <= hour <= 11:
                value = 0.0
            else:
                value = 0.2

        elif factor_type == 'day_of_week':
            weekday = context_data.get('weekday', 2)  # 0=Monday
            if weekday == 0:  # Monday
                value = 0.3
            elif weekday == 4:  # Friday
                value = 0.2
            else:
                value = 0.0

        elif factor_type == 'user_experience':
            success_count = context_data.get('success_count', 0)
            if success_count == 0:
                value = 1.0
            elif success_count <= 4:
                value = 0.6
            elif success_count <= 19:
                value = 0.3
            elif success_count <= 49:
                value = 0.1
            else:
                value = 0.0

        elif factor_type == 'error_history':
            error_count = context_data.get('recent_error_count', 0)
            total_count = context_data.get('recent_total_count', 0)
            if total_count > 0:
                value = error_count / total_count
            else:
                value = 0.0

        elif factor_type == 'workload':
            actions_last_hour = context_data.get('actions_last_hour', 0)
            if actions_last_hour > 20:
                value = 0.8
            elif actions_last_hour > 10:
                value = 0.5
            elif actions_last_hour > 5:
                value = 0.2
            else:
                value = 0.0

        elif factor_type == 'time_since_break':
            minutes_since_break = context_data.get('minutes_since_break', 0)
            hours = minutes_since_break / 60.0
            if hours > 4:
                value = 0.7
            elif hours > 3:
                value = 0.4
            elif hours > 2:
                value = 0.2
            else:
                value = 0.0

        elif factor_type == 'repetition':
            same_action_count = context_data.get('same_action_count', 0)
            if same_action_count > 10:
                value = 0.6
            elif same_action_count > 5:
                value = 0.3
            else:
                value = 0.0

        return value * self.weight
