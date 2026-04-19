# PharmaGeo CM

PharmaGeo CM est une plateforme de gestion et de cartographie des pharmacies au Cameroun. Elle permet aux utilisateurs de localiser les pharmacies, de consulter les détails des établissements et de gérer les informations via un tableau de bord administrateur.

## Structure du Projet

- **`frontend/`** : Application web moderne construite avec Angular.
- **`backend/`** : API REST performante développée avec FastAPI (Python).
- **`nginx/`** : Configuration du serveur web et du reverse proxy.
- **`database/`** : Scripts et configurations liés à la base de données.

## Installation et Lancement

### Prérequis
- Docker et Docker Compose
- Node.js (pour le développement frontend)
- Python 3.10+ (pour le développement backend)

### Lancement avec Docker
Pour lancer l'ensemble du projet :
```bash
docker-compose up --build
```

### Développement Backend
1. Accédez au dossier `backend`.
2. Installez les dépendances : `pip install -r requirements.txt`.
3. Lancez le serveur : `uvicorn app.main:app --reload`.

### Développement Frontend
1. Accédez au dossier `frontend`.
2. Installez les dépendances : `npm install`.
3. Lancez l'application : `npm start`.

## Fonctionnalités
- 📍 Cartographie interactive des pharmacies.
- 🔍 Recherche avancée (par nom, ville, quartier).
- 🛡️ Authentification sécurisée (JWT, 2FA).
- 📊 Tableau de bord administrateur avec statistiques en temps réel.
- 📱 Design responsive pour mobile et desktop.

## Auteur
**Nathanael Ketsiam**
