# Compte rendu · TP6 — Conteneuriser MaintAI

**Groupe 7** · **Membres** : sara hasnaoui à renseigner · **Date des vérifications** :  12 décembre 2026

## 1. Mise en place

```text
Hello from Docker!
Client 29.2.1 / Server 29.2.1
```

Les données, le modèle et le fichier de configuration étaient déjà présents. La sortie du premier pytest sur le starter n’a pas été conservée. Le résultat de la suite actuelle figure à la section 5.

## 2. Image et conteneur

1. Une image est un paquet versionné contenant l’environnement et le code. Un conteneur est une instance de cette image avec son propre processus, son système de fichiers et son réseau.
2. Docker installe les dépendances avant de copier le code. Si seule une source change, la couche d’installation reste réutilisable.
3. Le modèle sérialisé a été entraîné avec scikit-learn 1.8.0. Figer cette version garantit que l’inférence utilise la même version, ce qu’une borne minimale seule ne garantit pas.
4. MLflow sert au suivi des entraînements, DVC au versionnement des données et pytest aux tests. L’API et l’interface utilisent les dépendances listées dans requirements-docker.txt.

## 3. Sprint 1 · Dockerfile

```dockerfile
# Image de base
FROM python:3.11-slim

# Dossier de travail
WORKDIR /app

# Installation des dépendances
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Copie du code source
COPY maintai ./maintai
COPY ui ./ui

# Variables d'environnement
ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

# Port de l'API
EXPOSE 8000

# Démarrage de l'API
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée relevée dans l’ADR 005 | Taille affichée lors de la vérification |
|---|---:|---|
| Premier build | 303,2 s | Taille historique non relevée |
| Après modification du code | 2,8 s | Taille historique non relevée |
| Image maintai:0.4.0 vérifiée | Reconstruction avec cache | 1,13 GB sur disque, 259 MB de contenu |

Le journal de reconstruction indique `CACHED` pour la copie des dépendances et leur installation. Docker réutilise les couches déjà construites dont les entrées n’ont pas changé.

## 4. Sprint 1 · Conteneur API

Commande PowerShell à lancer depuis TP6, port 8000 disponible.

```powershell
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}/models:/app/models:ro" maintai:0.4.0
```

Essai réalisé sur le port hôte 8003 avec le même montage et la même configuration.

| Essai | Réponse observée |
|---|---|
| `GET /health` | HTTP 200, `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | HTTP 401, clé absente ou invalide |
| `POST /v1/predict` avec la clé | HTTP 200, `failure_probability=0.9475`, `alert=true`, `threshold=0.3` |

**Sans volume.** `/health` répond HTTP 200 avec `model_loaded=false`. Avec une clé valide, la prédiction répond HTTP 503 car le modèle est absent du conteneur.

**Écoute sur 127.0.0.1.** Uvicorn écoute sur la boucle locale du conteneur. La requête vers `localhost:8002/health` depuis l’hôte s’est terminée sans réponse HTTP. Le transfert du port Docker atteint l’interface réseau du conteneur, où Uvicorn n’écoute pas.

## 5. Sprint 2 · Docker Compose

```yaml
# MaintAI en deux conteneurs : API et interface Streamlit

services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0",
              "--server.port=8501",
              "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Les services `tp6-api-1` (port 8000) et `tp6-ui-1` (port 8501) sont tous deux passés à l’état `Up` dans `docker compose ps`.

La barre latérale prend l’URL `http://api:8000` depuis `MAINTAI_API_URL`, définie dans le service `ui`.

```text
Depuis ui, http://api:8000/health       → {"status":"ok","model_loaded":true}
Depuis ui, http://localhost:8000/health → httpx.ConnectError: [Errno 111] Connection refused
```

Le test de l’interface dans le service `ui` a soumis le relevé par défaut à l’API et affiché **95 %** de probabilité de panne.

Compose résout `api` vers le conteneur FastAPI. Dans `ui`, `localhost` désigne le conteneur Streamlit. Depuis le PC, le port publié permet d’atteindre l’API sur `localhost:8000`.

`docker compose down` supprime les conteneurs et le réseau du projet. L’image locale et les fichiers montés depuis le PC restent disponibles.

```text
38 passed, 6 warnings in 155.73s (0:02:35)
```

## 6. Décision · ADR 005

L’image contient le code et les dépendances figées, tandis que le modèle et les données arrivent par des montages en lecture seule. Le modèle peut ainsi évoluer indépendamment de l’image, à condition de rester compatible avec les bibliothèques du conteneur.

## 7. Questions de compréhension

1. Le Dockerfile installe les bibliothèques et copie le code dans l’image. Au lancement, un volume fournit le modèle au service API, un deuxième volume fournit les données à Streamlit et le fichier `.env` fournit la clé au service API.
2. Une image peut être copiée ou publiée. Une clé embarquée pourrait être récupérée par une personne ayant accès à l’image. L’injection au lancement permet aussi de remplacer la clé sans reconstruire l’image.
3. Le wheel du TP4 distribue le code Python et le TP5 permet de retrouver les données et l’entraînement. Docker fixe aussi l’environnement d’exécution, dont Python et les bibliothèques, et Compose décrit comment lancer les deux services ensemble.

## 8. Rendu Git

- Pull request : lien à renseigner après ouverture.
- Tag `tp6` : à créer sur le commit fusionné, puis à pousser.
- Vérification locale : Git ignore `.env`, `models/model.joblib`, `data/sensors.csv` et `mlflow.db`.

## 9. Ce qui reste flou

À compléter par le groupe selon les questions qui restent après la démonstration.
