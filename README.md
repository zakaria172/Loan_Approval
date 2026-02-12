# Loan Approval Prediction System

Application de prédiction d'approbation de prêts avec Machine Learning, API FastAPI, et base de données PostgreSQL.

## 📋 Table des Matières

- [Architecture](#architecture)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Configuration de la Base de Données](#configuration-de-la-base-de-données)
- [Utilisation](#utilisation)
- [Structure du Projet](#structure-du-projet)

## 🏗️ Architecture

- **Base de données** : PostgreSQL 15 (Dockerisée)
- **ORM** : SQLAlchemy
- **Modèle ML** : Scikit-learn (model.pkl)
- **API** : FastAPI (à venir)
- **Frontend** : HTML/CSS/JavaScript (à venir)

## 📦 Prérequis

- Docker Desktop installé et en cours d'exécution
- Python 3.8+
- pip (gestionnaire de packages Python)

## 🚀 Installation

### 1. Installer les dépendances Python

```bash
cd C:\Users\Administrator\Desktop\cc
pip install -r requirements.txt
```

### 2. Démarrer PostgreSQL avec Docker

```bash
docker-compose up -d
```

Attendez environ 10-15 secondes que le container PostgreSQL soit prêt (health check).

### 3. Initialiser la base de données

```bash
python init_db.py
```

Cette commande va :
- Créer les tables `users` et `predictions`
- Créer un utilisateur admin par défaut

## 🗄️ Configuration de la Base de Données

### Schéma de la Base de Données

#### Table `users`

| Colonne    | Type          | Description                        |
|------------|---------------|------------------------------------|
| id         | INTEGER       | Clé primaire                       |
| email      | VARCHAR(255)  | Email unique de l'utilisateur      |
| password   | VARCHAR(255)  | Mot de passe hashé (bcrypt)        |
| role       | ENUM          | Rôle : 'user' ou 'admin'           |

#### Table `predictions`

| Colonne      | Type          | Description                        |
|--------------|---------------|------------------------------------|
| id           | INTEGER       | Clé primaire                       |
| user_id      | INTEGER       | Clé étrangère vers users.id        |
| input_data   | JSON          | Données d'entrée du prêt           |
| prediction   | VARCHAR(50)   | Résultat : "Approved" ou "Rejected"|
| probability  | FLOAT         | Probabilité de la prédiction (0-1) |
| created_at   | TIMESTAMP     | Date de création                   |

### Identifiants par Défaut

**Admin User** :
- Email : `admin@example.com`
- Mot de passe : `admin123`
- Rôle : `admin`

**PostgreSQL** :
- Host : `localhost`
- Port : `5432`
- Database : `loandb`
- User : `loanuser`
- Password : `loanpass123`

> ⚠️ **Important** : Changez ces identifiants en production !

## 💻 Utilisation

### Vérifier que PostgreSQL fonctionne

```bash
docker ps
```

Vous devriez voir le container `cc-postgres` en cours d'exécution.

### Se connecter à PostgreSQL

```bash
docker exec -it cc-postgres psql -U loanuser -d loandb
```

### Commandes SQL utiles

```sql
-- Lister les tables
\dt

-- Voir les utilisateurs
SELECT id, email, role FROM users;

-- Voir les prédictions
SELECT * FROM predictions;

-- Quitter
\q
```

### Arrêter PostgreSQL

```bash
docker-compose down
```

### Arrêter et supprimer les données

```bash
docker-compose down -v
```

## 📁 Structure du Projet

```
cc/
├── database/
│   ├── __init__.py          # Package initialization
│   ├── models.py            # SQLAlchemy models (User, Prediction)
│   └── connection.py        # Database connection & session
├── docker-compose.yml       # Docker configuration
├── .env                     # Environment variables
├── .gitignore              # Git ignore file
├── init_db.py              # Database initialization script
├── requirements.txt        # Python dependencies
├── model.pkl               # Trained ML model
├── dataset.csv             # Training dataset
└── README.md               # This file
```

## 🔧 Prochaines Étapes

1. ✅ Base de données PostgreSQL configurée
2. ⏳ Créer l'API FastAPI pour les prédictions
3. ⏳ Implémenter l'authentification JWT
4. ⏳ Créer le frontend HTML/CSS/JavaScript
5. ⏳ Dockeriser l'ensemble de l'application

## 📝 Notes

- Les mots de passe sont hashés avec bcrypt
- Les données sont persistées dans un volume Docker
- L'authentification JWT sera implémentée prochainement
- Le modèle ML (model.pkl) est prêt pour l'intégration
