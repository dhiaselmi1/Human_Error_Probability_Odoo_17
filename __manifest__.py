# -*- coding: utf-8 -*-
{
    'name': 'Human Error Probability',
    'version': '17.0.1.0.0',
    'category': 'Tools',
    'summary': 'Détection et prévention des erreurs humaines en temps réel',
    'description': """
        Module de calcul de probabilité d'erreur humaine.
        Analyse le contexte (heure, fatigue, charge de travail, expérience)
        pour décider si une action doit être autorisée, validée ou bloquée.
    """,
    'author': 'Custom',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/error_probability_rule_data.xml',
        'data/error_probability_action_data.xml',
        'views/error_probability_user_views.xml',
        'views/error_probability_rule_views.xml',
        'views/error_probability_action_views.xml',
        'views/error_probability_execution_views.xml',
        'wizard/validation_wizard_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
