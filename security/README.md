# 🔒 Security Toolkit

Ce dossier contient les outils de sécurité pour analyser et tester le projet.

## 📋 Vue d'ensemble

| Script | Objectif | Sortie |
|--------|----------|--------|
| `dependency_check.py` | Analyse des vulnérabilités des dépendances Python | `dependency_report.json` |
| `run_bandit.py` | Analyse statique de sécurité du code Python | `bandit_report.json` |
| `endpoint_smoketests.py` | Tests de base des endpoints API | Sortie console |

---

## 🔍 Scripts détaillés

### 1. dependency_check.py

**Objectif :** Analyse des vulnérabilités des dépendances Python installées

**Fonctionnement :**
1. Vérifie si `pip-audit` est installé
2. Scanne toutes les dépendances Python
3. Génère un rapport JSON des vulnérabilités
4. Affiche un résumé dans le terminal

**Utilisation :**
```bash
python dependency_check.py
```

**Prérequis :**
```bash
pip install pip-audit
```

---

### 2. run_bandit.py

**Objectif :** Analyse statique de sécurité du code Python

**Détecte :**
- Fonctions dangereuses (`eval`, `pickle`, etc.)
- Secrets codés en dur
- Entrées utilisateur non protégées
- Opérations système risquées
- Imports problématiques

**Utilisation :**
```bash
python run_bandit.py
```

**Commande exécutée :**
```bash
bandit -r . -f json -o bandit_report.json
```

---

### 3. endpoint_smoketests.py

**Objectif :** Tests de base pour vérifier le bon fonctionnement de l'API

**Tests effectués :**
- **GET /ping** : Vérification que le serveur répond
- **POST /message** : Test avec données invalides

**Utilisation :**
```bash
python endpoint_smoketests.py
```

**Configuration :**
Modifier `BASE_URL` selon votre environnement (défaut: `http://localhost:3000`)

---

## 🚀 Exécution complète

Pour lancer tous les tests de sécurité :

```bash
# 1. Analyse des dépendances
python dependency_check.py

# 2. Analyse du code
python run_bandit.py

# 3. Tests des endpoints
python endpoint_smoketests.py
```

## 📊 Rapports générés

| Fichier | Contenu |
|---------|----------|
| `dependency_report.json` | Vulnérabilités des dépendances Python |
| `bandit_report.json` | Problèmes de sécurité dans le code |

## 🔧 Intégration CI/CD

Ces scripts peuvent être intégrés dans GitLab CI/CD pour des vérifications automatiques :

```yaml
security_check:
  script:
    - cd security
    - python dependency_check.py
    - python run_bandit.py
    - python endpoint_smoketests.py
  artifacts:
    reports:
      - security/*.json
```

## ⚠️ Notes importantes

- Les scripts sont conçus pour être simples et facilement extensibles
- Assurez-vous que le backend est démarré avant d'exécuter les smoke tests
- Les rapports JSON peuvent être intégrés dans des outils de monitoring de sécurité