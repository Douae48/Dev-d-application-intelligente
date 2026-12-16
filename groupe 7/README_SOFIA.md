
# EnergiCast — Backend API & Déploiement

## 1. Présentation générale

| Information | Description |
|---|---|
| Projet | EnergiCast |
| Groupe | 7 |
| Responsable Backend et Déploiement | Sofia Hazime |
| Responsable Data & Machine Learning | Douae Kouchih |
| Responsable Frontend et Assistant intelligent | Sara Hasnaoui |
| Version API | 1.0.0 |
| Branche de développement | feature/g7-sofia-backend |

EnergiCast est une application intelligente de prévision de la
consommation énergétique d'un bâtiment à partir de données
historiques et météorologiques.

Ma contribution consiste à concevoir, développer, tester et
conteneuriser le backend permettant d'exploiter le modèle
Machine Learning à travers une API REST.

---

## 2. Objectifs de ma contribution

- Concevoir une API REST avec FastAPI.
- Intégrer le modèle Machine Learning existant.
- Exposer les fonctionnalités de prédiction énergétique.
- Assurer la validation des données entrantes.
- Gérer les erreurs et les indisponibilités du modèle.
- Mettre en place la journalisation des requêtes.
- Exposer les métriques de performance du modèle.
- Harmoniser les réponses avec le contrat API.
- Développer des tests automatisés.
- Conteneuriser le backend avec Docker.
- Préparer l'intégration avec Streamlit.

---

## 3. Architecture technique

L'architecture repose sur une séparation des responsabilités
entre la présentation, le backend et le Machine Learning.

```mermaid
flowchart TD
    A[Streamlit et Assistant intelligent]
    B[API REST FastAPI]
    C[Validation Pydantic]
    D[Modules Machine Learning]
    E[Random Forest entraîné]
    F[Fichiers JSON des métriques]
    G[Réponse JSON]

    A -->|HTTP JSON| B
    B --> C
    C --> D
    D --> E
    E --> G
    B --> F
    F --> G
    G --> A
```

Le backend constitue la couche intermédiaire entre
l'interface utilisateur et les fonctionnalités prédictives.

Le frontend n'a pas besoin de charger directement le modèle
ni de reconstruire les variables utilisées pendant
l'entraînement.

---

## 4. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python 3.11.14 | Langage de développement |
| FastAPI | Développement de l'API REST |
| Pydantic | Validation des requêtes |
| Uvicorn | Serveur ASGI |
| Pytest | Tests automatisés |
| HTTPX | Tests des endpoints HTTP |
| Docker | Conteneurisation du backend |
| Docker Compose | Configuration et orchestration |
| Git | Gestion des versions |
| GitHub | Collaboration et intégration |
| Git LFS | Récupération du modèle volumineux |
| Swagger UI | Documentation interactive de l'API |
| Logging | Journalisation et diagnostic |
| JSON | Format des échanges |

---

## 5. Structure des fichiers

```text
groupe 7/
│
├── backend/
│   ├── __init__.py
│   └── main.py
│
├── tests/
│   └── test_backend_api.py
│
├── Dockerfile.backend
├── docker-compose.yml
├── .dockerignore
├── requirements-backend.txt
└── README_SOFIA.md
```

### Description des fichiers

| Fichier | Responsabilité |
|---|---|
| backend/main.py | API REST, validation, logs et gestion des erreurs |
| backend/__init__.py | Initialisation du package Python |
| tests/test_backend_api.py | Tests automatisés du backend |
| Dockerfile.backend | Construction de l'image Docker |
| docker-compose.yml | Configuration du service backend |
| .dockerignore | Exclusion des fichiers inutiles |
| requirements-backend.txt | Dépendances du backend |
| README_SOFIA.md | Documentation de ma contribution |

Les modules Data et Machine Learning existants sont
réutilisés sans modification de leur code source.

---

## 6. Endpoints de l'API

L'API expose quatre endpoints principaux.

| Méthode | Endpoint | Fonction |
|---|---|---|
| GET | /health | Vérification de la disponibilité du service |
| POST | /v1/predict | Prédiction énergétique à une heure |
| POST | /v1/forecast | Prévision récursive de 1 à 24 heures |
| GET | /v1/metrics | Consultation des performances du modèle |

### 6.1. Healthcheck

```http
GET /health
```

Réponse attendue :

```json
{
    "status": "healthy",
    "model_loaded": true,
    "model": "random_forest_tuned",
    "building_id": "Hog_office_Bill"
}
```

Cet endpoint vérifie que le modèle Machine Learning
peut être chargé.

En cas d'indisponibilité du modèle, le service retourne
un code HTTP 503.

### 6.2. Prédiction H+1

```http
POST /v1/predict
```

Cet endpoint permet de prédire la consommation énergétique
pour une heure cible.

Exemple de construction d'une requête :

```python
payload = {
    "building_id": "Hog_office_Bill",
    "timestamp": "2017-12-31T00:00:00",
    "temperature": -10.0,
    "history": [180.0] * 168
}
```

Les valeurs historiques de cet exemple sont fictives
et utilisées uniquement pour tester l'API.

Principaux champs de réponse :

- building_id
- timestamp
- prediction_kwh
- horizon_hours
- model

### 6.3. Prévision récursive

```http
POST /v1/forecast
```

Cet endpoint permet de générer des prévisions énergétiques
sur un horizon compris entre 1 et 24 heures.

```python
payload = {
    "building_id": "Hog_office_Bill",
    "start_timestamp": "2017-12-31T00:00:00",
    "history": [180.0] * 168,
    "future_temperatures": [-10.0] * 24,
    "horizon": 24
}
```

La réponse contient notamment :

- Les prévisions horaires.
- La consommation totale prévue.
- La consommation moyenne prévue.
- La consommation minimale prévue.
- La consommation maximale prévue.
- Les dates de début et de fin.
- L'horizon de prévision.
- La stratégie de prévision récursive.

### 6.4. Métriques du modèle

```http
GET /v1/metrics
```

Cet endpoint exploite directement les fichiers :

```text
models/metrics.json
models/forecast_summary.json
```

Les résultats sont structurés conformément au contrat API.

```text
building_id
model
number_of_features
one_hour
recursive_forecast
daily_total
temperature_source
```

Les métriques ne sont pas codées manuellement dans
le backend. Elles sont récupérées dynamiquement
depuis les fichiers produits par le module ML.

---

## 7. Validation des données

La validation est assurée par Pydantic et des contrôles
métier complémentaires.

| Donnée | Contrainte |
|---|---|
| Bâtiment | Hog_office_Bill |
| Historique | Exactement 168 valeurs |
| Consommations | Finies et non négatives |
| Températures | Valeurs numériques finies |
| Horizon | Entier compris entre 1 et 24 |
| Températures futures | Nombre égal à l'horizon |
| Dates | Format ISO compatible |
| Fuseau horaire | Aucun fuseau explicite |
| Alignement temporel | Heure exacte |

L'historique de 168 heures correspond aux sept jours
précédant la première heure cible.

La continuité chronologique doit être garantie par
la source des données, car l'historique transmis
ne contient pas de timestamps individuels.

---

## 8. Gestion des erreurs

Le backend distingue les erreurs de validation,
les erreurs internes et les indisponibilités.

| Code HTTP | Signification |
|---|---|
| 200 | Requête traitée avec succès |
| 422 | Données invalides ou bâtiment non supporté |
| 500 | Erreur interne pendant le traitement |
| 503 | Modèle ou métriques indisponibles |

Les exceptions inattendues sont journalisées côté serveur.

Les traces techniques internes ne sont pas directement
exposées aux utilisateurs lors des erreurs 500.

---

## 9. Journalisation

Un middleware HTTP permet de journaliser les requêtes
entrantes et leurs résultats.

Les informations enregistrées comprennent :

- La méthode HTTP.
- Le chemin de l'endpoint.
- Le code de réponse HTTP.
- La durée de traitement.
- Les erreurs internes.
- Les événements liés au modèle Machine Learning.

Exemple de format :

```text
GET /health | Status: 200 | Duration: 0.001s
```

La journalisation facilite le diagnostic et le suivi
du comportement de l'application.

---

## 10. Intégration Machine Learning

Le backend réutilise les fonctions existantes :

```python
from energicast.predict import load_model
from energicast.predict import predict_one_hour
from energicast.forecast import forecast_recursive
```

Le modèle utilisé est :

```text
random_forest_tuned
```

Le fichier du modèle est :

```text
models/best_model.joblib
```

Le cycle de vie FastAPI utilise un lifespan afin
de tenter le chargement du modèle au démarrage.

Si le modèle est indisponible, le service peut
rester accessible et retourner une erreur HTTP 503
sur le healthcheck.

Aucun réentraînement du modèle n'est effectué
par le backend lors des requêtes.

### Performances du modèle intégré

| Indicateur | H+1 | Prévision récursive 24h |
|---|---:|---:|
| MAE | 5.4613 | 17.2109 |
| RMSE | 14.5047 | 34.2220 |
| R² | 0.9729 | 0.8492 |
| MAPE | 2.1088 % | 7.4299 % |

Ces résultats proviennent de l'évaluation réalisée
par la responsable Data & Machine Learning.

Ils sont exposés par le backend et ne constituent
pas une nouvelle évaluation réalisée par celui-ci.

---

## 11. Conteneurisation Docker

### 11.1. Dockerfile

Le fichier Dockerfile.backend permet de construire
un environnement d'exécution indépendant de la machine hôte.

Caractéristiques principales :

- Image de base Python 3.11.14-slim.
- Répertoire de travail /app.
- Installation des dépendances.
- Intégration des modules Machine Learning.
- Intégration du backend.
- Intégration du modèle entraîné.
- Exposition du port 8000.
- Démarrage du serveur Uvicorn.

### 11.2. Dockerignore

Le fichier .dockerignore permet d'exclure les éléments
non nécessaires à l'exécution du backend :

- Environnement virtuel local.
- Historique Git.
- Fichiers temporaires Python.
- Notebooks.
- Données brutes.
- Modèles candidats.
- Tests.
- Fichiers de configuration locaux.

### 11.3. Docker Compose

Docker Compose permet de configurer le service backend
et son environnement réseau.

| Paramètre | Valeur |
|---|---|
| Service | backend |
| Conteneur | energicast-backend |
| Image | energicast-backend:1.0.0 |
| Port interne | 8000 |
| Port externe | 8000 |
| Réseau | energicast-network |
| Type de réseau | bridge |
| Redémarrage | unless-stopped |
| Healthcheck | GET /health |

Le healthcheck automatique permet de vérifier
régulièrement la disponibilité du service.

---

## 12. Installation et exécution

### 12.1. Récupération du projet

```bash
git clone https://github.com/Douae48/Dev-d-application-intelligente.git

cd "Dev-d-application-intelligente/groupe 7"

git lfs install
git lfs pull
```

La branche utilisée pendant le développement backend est :

```bash
git switch feature/g7-sofia-backend
```

Cette branche doit être disponible sur le dépôt distant
pour pouvoir être récupérée après un nouveau clonage.

### 12.2. Exécution locale sous Windows

```powershell
uv venv --python 3.11.14

.venv\Scripts\Activate.ps1

uv pip install -r requirements-backend.txt
```

Lancer le serveur :

```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

### 12.3. Exécution avec Docker

```bash
docker compose up -d --build
```

Vérifier l'état du conteneur :

```bash
docker compose ps
```

Consulter les logs :

```bash
docker compose logs backend
```

Arrêter les services :

```bash
docker compose down
```

### 12.4. Documentation interactive

Une fois le backend lancé :

- API : http://localhost:8000
- Swagger UI : http://localhost:8000/docs
- ReDoc : http://localhost:8000/redoc
- OpenAPI : http://localhost:8000/openapi.json
- Healthcheck : http://localhost:8000/health
- Métriques : http://localhost:8000/v1/metrics

---

## 13. Tests automatisés

Les tests backend sont regroupés dans :

```text
tests/test_backend_api.py
```

### 13.1. Couverture fonctionnelle

Les tests vérifient notamment :

- La disponibilité du service.
- La récupération des métriques.
- La prédiction H+1.
- La prévision sur une heure.
- La prévision sur 24 heures.
- Le rejet des historiques insuffisants.
- Le rejet des historiques trop longs.
- Le rejet des consommations négatives.
- Le rejet des températures invalides.
- Le rejet des dates invalides.
- Le rejet des dates non alignées.
- Le rejet des bâtiments non supportés.
- Le rejet des horizons invalides.
- La cohérence du nombre de températures.
- La cohérence des totaux prévisionnels.
- La gestion des indisponibilités du modèle.
- La gestion des erreurs internes.
- La cohérence entre predict et forecast H+1.

Les tests de panne utilisent monkeypatch afin
de simuler des exceptions sans supprimer
ni détériorer le modèle réel.

### 13.2. Exécution des tests

Installer les dépendances nécessaires aux tests :

```powershell
uv pip install -r requirements-ml.txt
uv pip install pytest httpx
```

Tests backend :

```powershell
python -m pytest tests/test_backend_api.py -v
```

Tests globaux :

```powershell
python -m pytest -q
```

### 13.3. Résultats obtenus

| Catégorie | Tests réussis | Échecs |
|---|---:|---:|
| Data & Machine Learning | 89 | 0 |
| Backend API | 22 | 0 |
| Total | 111 | 0 |

Résultat des tests backend :

```text
22 passed, 1 warning in 8.34s
```

Résultat global :

```text
111 passed, 1 warning in 7.39s
```

Taux de réussite : 100 %.

Un avertissement de dépréciation concernant
HTTPX et Starlette est présent, sans échec
des tests.

---

## 14. Intégration avec le Frontend

Le backend est conçu pour être consommé par
l'interface Streamlit et l'assistant intelligent.

### Exécution locale

```text
http://localhost:8000
```

### Communication entre conteneurs

Lorsque le frontend sera connecté au même réseau
Docker Compose :

```text
http://backend:8000
```

Il est recommandé de configurer l'adresse de l'API
à travers une variable d'environnement.

```python
import os

API_URL = os.getenv(
    "ENERGICAST_API_URL",
    "http://localhost:8000"
)
```

Exemple d'appel depuis le frontend :

```python
import requests

response = requests.post(
    f"{API_URL}/v1/predict",
    json=payload,
    timeout=30
)

response.raise_for_status()

prediction = response.json()
```

Pour les prévisions récursives, un délai maximal
plus important peut être utilisé.

L'intégration effective avec le frontend de Sara
devra être validée lors de l'assemblage final
des contributions.

---

## 15. Harmonisation du contrat API

Le backend a été développé à partir du contrat
disponible dans :

```text
docs/API_CONTRACT.md
```

Les structures des réponses health et metrics
ont été harmonisées avec ce contrat.

Certaines décisions d'implémentation ont été retenues :

- Exactement 168 consommations historiques.
- Code HTTP 422 pour un bâtiment non supporté.
- Horizon obligatoire dans les requêtes de prévision.
- Identifiant du bâtiment fourni par défaut.
- Métriques récupérées depuis les fichiers JSON.
- Chargement du modèle tenté au démarrage.

Ces décisions doivent être communiquées aux
autres membres du groupe pour assurer
la compatibilité des composants.

---

## 16. Limites et perspectives

### Limites actuelles

- Un seul bâtiment est pris en charge.
- L'horizon maximal est de 24 heures.
- Un historique de 168 heures est nécessaire.
- Les températures futures doivent être fournies.
- Aucun intervalle de confiance n'est exposé.
- La continuité temporelle de l'historique ne peut
  pas être vérifiée à partir des seules consommations.
- L'API ne dispose pas encore d'authentification.
- Le déploiement réalisé concerne un environnement local.
- Les tests de charge ne sont pas encore réalisés.

Les performances historiques du modèle reposent
sur des températures observées et non sur
des prévisions météorologiques réelles.

### Perspectives d'amélioration

- Intégration d'une source météorologique.
- Prise en charge de plusieurs bâtiments.
- Authentification et sécurisation de l'API.
- Monitoring avancé des performances.
- Intégration continue avec GitHub Actions.
- Tests de charge et de concurrence.
- Versionnement avancé des modèles.
- Déploiement sur une infrastructure distante.

---

## 17. Bilan de ma contribution

| Fonctionnalité | Statut |
|---|---|
| Développement FastAPI | Réalisé |
| Intégration du modèle ML | Réalisé |
| Prédiction H+1 | Réalisé |
| Prévision récursive | Réalisé |
| Validation Pydantic | Réalisé |
| Gestion des erreurs | Réalisé |
| Journalisation | Réalisé |
| Endpoint des métriques | Réalisé |
| Harmonisation du contrat API | Réalisé |
| Tests automatisés | 22/22 réussis |
| Tests globaux | 111/111 réussis |
| Dockerfile | Réalisé |
| Docker Compose | Réalisé |
| Healthcheck automatique | Réalisé |
| Documentation technique | Réalisé |
| Intégration frontend finale | À valider |

Cette contribution permet de transformer le modèle
Machine Learning développé par le groupe en un
service applicatif accessible à travers une API REST,
testé et conteneurisé.

Elle fournit une base technique pour l'intégration
du modèle dans une application intelligente
de prévision énergétique.

---

**Auteur : Sofia Hazime**

**Projet : EnergiCast — Groupe 7**

**Responsabilité : Backend API & Déploiement**

**Année universitaire : 2026-2027**
