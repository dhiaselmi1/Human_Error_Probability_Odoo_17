# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions


class ValidationCodeWizard(models.TransientModel):
    _name = 'validation.code.wizard'
    _description = 'Assistant de Validation par Code Secret'

    execution_id = fields.Many2one('error.probability.execution', string='Exécution',
                                    required=True, readonly=True)
    validator_user_id = fields.Many2one('error.probability.user', string='Validateur',
                                         required=True,
                                         domain=[('role', 'in', ['admin', 'manager'])],
                                         help='Sélectionnez l\'administrateur ou manager qui valide')
    secret_code = fields.Char(string='Code Secret', required=True, password=True,
                               help='Entrez le code secret du validateur')
    message = fields.Char(string='Message', readonly=True)

    def action_validate(self):
        self.ensure_one()
        try:
            self.execution_id.action_validate_with_code(
                self.secret_code,
                validator_user_id=self.validator_user_id.id
            )
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Validation réussie',
                    'message': f'L\'action a été validée par {self.validator_user_id.name}.',
                    'type': 'success',
                    'sticky': False,
                }
            }
        except exceptions.UserError as e:
            raise exceptions.UserError(str(e))
