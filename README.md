# 🛡️ Human Error Probability — Odoo Module

> **Prévention intelligente des erreurs humaines en temps réel dans Odoo 17**

---

## 📖 Description

**Human Error Probability** est un module Odoo 17 qui analyse le contexte de travail d'un utilisateur en temps réel pour calculer un score de risque d'erreur humaine, puis décide automatiquement si une action doit être **autorisée**, **soumise à validation**, ou **complètement bloquée**.

Le module repose sur 7 facteurs de risque configurables (heure, fatigue, expérience, historique d'erreurs, charge de travail, etc.) combinés en un score pondéré de 0 à 100%. Il apprend progressivement du comportement de chaque utilisateur pour affiner ses décisions au fil du temps.

---

## 🎯 Problème résolu

Dans toute entreprise, les erreurs humaines coûtent cher :

| Situation | Risque |
|-----------|--------|
| 🌙 Travail tard le soir | Fatigue → erreurs de saisie |
| 😰 Surcharge de travail | Stress → manque d'attention |
| 🆕 Utilisateur novice | Inexpérience → mauvaise manipulation |
| 🔁 Actions répétitives | Pilote automatique → inattention |

Ce module intercepte ces situations **avant** que l'erreur ne se produise.

---

## ✨ Fonctionnalités

### 🔢 Calcul de score automatique
- Score de risque calculé automatiquement à chaque action (0% → 100%)
- 7 règles de risque configurables avec poids ajustables
- Détail complet du calcul affiché ligne par ligne

### 🚦 Trois niveaux de décision
| Score | Décision | Action |
|-------|----------|--------|
| 0% → seuil de validation | ✅ **Autorisé** | Action exécutée immédiatement |
| seuil validation → seuil blocage | ⚠️ **Validation requise** | Un admin doit entrer son code secret |
| > seuil de blocage | ❌ **Bloqué** | Action impossible dans ces conditions |

### 🔐 Validation par code secret
- Chaque administrateur/manager possède un code secret personnel
- Code stocké en **SHA-256** (jamais en clair en base de données)
- Popup de validation avec sélection du validateur et saisie du code

### 📈 Apprentissage progressif
- Plus un utilisateur accumule de succès → score futur plus bas
- Plus un utilisateur fait des erreurs → score futur plus élevé
- Historique des 30 derniers jours pris en compte

### ⚙️ Entièrement configurable
- Activer/désactiver chaque règle individuellement
- Modifier le poids de chaque facteur
- Configurer des seuils différents par type d'action
- Créer ses propres actions à surveiller

---

## 🧩 Les 7 règles de risque

| Règle | Poids | Logique |
|-------|-------|---------|
| ⏰ Heure de la journée | 0.15 | 3h du matin = 100% risque, 10h = 0% |
| 📅 Jour de la semaine | 0.08 | Lundi = 30%, Vendredi = 20% |
| 🎓 Expérience utilisateur | 0.20 | 0 succès = novice, 50+ = expert |
| 📊 Historique des erreurs | 0.25 | Ratio erreurs/exécutions (30 jours) |
| 💼 Charge de travail | 0.12 | >20 actions/heure = surchargé |
| ☕ Temps sans pause | 0.10 | >4h sans pause = fatigue cognitive |
| 🔁 Répétition | 0.10 | >10x même action/heure = pilote auto |

---

## 🗂️ Structure du projet

```
human_error_probability/
├── __init__.py
├── __manifest__.py
├── data/
│   ├── error_probability_rule_data.xml      # 7 règles par défaut
│   └── error_probability_action_data.xml    # 3 actions par défaut + séquence
├── models/
│   ├── __init__.py
│   ├── error_probability_user.py            # Utilisateurs & rôles & code secret
│   ├── error_probability_rule.py            # Règles de risque & logique de calcul
│   ├── error_probability_action.py          # Actions à surveiller & seuils
│   └── error_probability_execution.py      # Moteur principal : score & décision
├── security/
│   └── ir.model.access.csv
├── views/
│   ├── error_probability_user_views.xml
│   ├── error_probability_rule_views.xml
│   ├── error_probability_action_views.xml
│   ├── error_probability_execution_views.xml
│   └── menu_views.xml
└── wizard/
    ├── __init__.py
    ├── validation_wizard.py                 # Wizard de validation par code secret
    └── validation_wizard_views.xml
```

---

## 🚀 Installation

### Prérequis
- Odoo 17
- Module `mail` (inclus dans Odoo par défaut)

### Avec Docker

```bash
# 1. Cloner le dépôt
git clone https://github.com/votre-username/human_error_probability.git

# 2. Copier le module dans votre dossier addons
cp -r human_error_probability /chemin/vers/addons/

# 3. Redémarrer Odoo
docker compose restart odoo

# 4. Mettre à jour la liste des apps dans Odoo
# Apps → Mettre à jour la liste des applications

# 5. Rechercher et installer "Human Error Probability"
```

### Sans Docker

```bash
# Copier le dossier dans le chemin addons de votre Odoo
cp -r human_error_probability /odoo/addons/

# Redémarrer le service Odoo
sudo systemctl restart odoo

# Ou en ligne de commande
python odoo-bin -u human_error_probability -d votre_base
```

---

## 🔧 Configuration initiale

### 1. Créer les profils utilisateurs

Aller dans `🛡️ Prévention des Erreurs → Configuration → Utilisateurs → Nouveau`

| Champ | Description |
|-------|-------------|
| Nom complet | Nom affiché |
| Utilisateur Odoo | Lier à un compte Odoo existant |
| Rôle | `Admin` ou `Manager` pour les validateurs |
| Code Secret | Saisir puis cliquer **"💾 Enregistrer le code"** |

> ⚠️ Pour le code secret, ne pas utiliser le bouton "Sauvegarder" du formulaire — utiliser uniquement le bouton dédié **"💾 Enregistrer le code"**.

### 2. Configurer les actions à surveiller

Aller dans `Configuration → Actions à risque`

Les 3 actions créées par défaut sont :
- **Suppression d'enregistrement** — complexité 60%, blocage à 85%
- **Validation de paiement** — complexité 70%, blocage à 80%
- **Changement de droits** — complexité 50%, blocage à 90%

### 3. Ajuster les règles de risque

Aller dans `Configuration → Règles de risque` pour activer/désactiver des règles ou modifier leurs poids.

---

## 📋 Utilisation

### Créer une exécution

1. Aller dans `🛡️ Prévention des Erreurs → Exécutions → Nouveau`
2. Sélectionner l'**utilisateur** et l'**action**
3. Renseigner le champ **"Minutes sans pause"** (seule donnée manuelle)
4. **Sauvegarder** → le score est calculé et la décision est prise automatiquement

### Gérer les validations en attente

Aller dans `Exécutions → ⚠️ En attente de validation`

Pour valider :
1. Ouvrir l'exécution
2. Cliquer sur **"🔐 Valider avec code secret"**
3. Sélectionner le validateur (admin ou manager)
4. Saisir le code secret du validateur
5. Cliquer **"✅ Valider"**

---

## 📊 Exemple de calcul

```
Situation :
  👤 Utilisateur novice (0 succès)
  🕐 23h le soir
  📅 Lundi
  💼 15 actions cette heure
  ☕ 5h sans pause
  🔁 2 répétitions

Calcul :
  Base (validate_payment) : 0.70
  + Heure (23h)           : 0.8 × 0.15 = 0.120
  + Jour (lundi)          : 0.3 × 0.08 = 0.024
  + Expérience (novice)   : 1.0 × 0.20 = 0.200
  + Historique (0 erreurs): 0.0 × 0.25 = 0.000
  + Charge (15 actions/h) : 0.5 × 0.12 = 0.060
  + Pause (5h)            : 0.7 × 0.10 = 0.070
  + Répétition (2x)       : 0.0 × 0.10 = 0.000
  ──────────────────────────────────────────────
  Score total             : 1.174 → 100% (plafonné)

  Décision : ❌ ACTION BLOQUÉE
```

---

## 🛠️ Technologies

- **Odoo 17** — Framework ERP
- **Python 3** — Logique métier
- **PostgreSQL** — Base de données
- **XML** — Vues et données
- **SHA-256** — Hachage des codes secrets
- **Docker** — Environnement de déploiement

---

## 📄 Licence

Ce projet est sous licence **LGPL-3.0**.

---

## 👤 Auteur

Développé dans le cadre d'un projet de prévention des erreurs humaines en environnement ERP.

---

## 🤝 Contribution

Les contributions sont les bienvenues !

1. Forkez le projet
2. Créez une branche (`git checkout -b feature/nouvelle-fonctionnalite`)
3. Committez vos changements (`git commit -m 'Ajout nouvelle fonctionnalité'`)
4. Pushez la branche (`git push origin feature/nouvelle-fonctionnalite`)
5. Ouvrez une Pull Request

---

## 📬 Contact

Pour toute question ou suggestion, ouvrez une **Issue** sur GitHub.
