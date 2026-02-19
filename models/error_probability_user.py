# -*- coding: utf-8 -*-
from odoo import models, fields, api, exceptions
import hashlib


class ErrorProbabilityUser(models.Model):
    _name = 'error.probability.user'
    _description = 'Utilisateur - Probabilité Erreur'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Nom complet', required=True, tracking=True)
    user_id = fields.Many2one('res.users', string='Utilisateur Odoo', required=True,
                               ondelete='cascade', tracking=True)
    role = fields.Selection([
        ('admin', 'Administrateur'),
        ('manager', 'Manager'),
        ('user', 'Utilisateur'),
        ('auditor', 'Auditeur'),
    ], string='Rôle', required=True, default='user', tracking=True)
    active = fields.Boolean(default=True, tracking=True)

    secret_code = fields.Char(
        string='Nouveau Code Secret',
        help='Saisissez un code secret puis cliquez sur "Enregistrer le code".'
    )
    secret_code_hash = fields.Char(string='Hash du Code Secret', readonly=True)
    has_secret_code = fields.Boolean(
        string='✅ Code secret défini',
        compute='_compute_has_secret_code',
        store=False
    )

    total_executions = fields.Integer(string='Total Exécutions', default=0, readonly=True)
    total_successes = fields.Integer(string='Total Succès', default=0, readonly=True)
    total_errors = fields.Integer(string='Total Erreurs', default=0, readonly=True)
    success_rate = fields.Float(string='Taux de Succès (%)', compute='_compute_success_rate', store=True)

    execution_ids = fields.One2many('error.probability.execution', 'user_id', string='Exécutions')

    _sql_constraints = [
        ('user_id_unique', 'UNIQUE(user_id)', 'Un utilisateur Odoo ne peut avoir qu\'un seul profil.'),
    ]

    @api.depends('secret_code_hash')
    def _compute_has_secret_code(self):
        for rec in self:
            rec.has_secret_code = bool(rec.secret_code_hash)

    @api.depends('total_successes', 'total_executions')
    def _compute_success_rate(self):
        for rec in self:
            if rec.total_executions > 0:
                rec.success_rate = (rec.total_successes / rec.total_executions) * 100
            else:
                rec.success_rate = 0.0

    def _hash_code(self, code):
        return hashlib.sha256(code.strip().encode()).hexdigest()

    @api.model
    def create(self, vals):
        if vals.get('secret_code'):
            vals['secret_code_hash'] = self._hash_code(vals['secret_code'])
            vals['secret_code'] = ''
        return super().create(vals)

    def write(self, vals):
        if vals.get('secret_code'):
            vals['secret_code_hash'] = self._hash_code(vals['secret_code'])
            vals['secret_code'] = ''
        return super().write(vals)

    def action_set_secret_code(self):
        self.ensure_one()
        if not self.secret_code:
            raise exceptions.UserError(
                'Veuillez saisir un code secret dans le champ avant de cliquer sur ce bouton.'
            )
        self.write({
            'secret_code_hash': self._hash_code(self.secret_code),
            'secret_code': '',
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '✅ Code secret enregistré',
                'message': 'Le code secret a été enregistré avec succès.',
                'type': 'success',
                'sticky': False,
            }
        }

    def action_reset_secret_code(self):
        self.ensure_one()
        self.write({'secret_code_hash': '', 'secret_code': ''})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '🔄 Code secret réinitialisé',
                'message': 'Le code secret a été supprimé.',
                'type': 'warning',
                'sticky': False,
            }
        }

    def verify_secret_code(self, code):
        self.ensure_one()
        if not self.secret_code_hash:
            return False
        return self.secret_code_hash == self._hash_code(code)

    @api.model
    def get_user_profile(self, user_id=None):
        if not user_id:
            user_id = self.env.user.id
        return self.search([('user_id', '=', user_id)], limit=1)