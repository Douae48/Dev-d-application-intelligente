# Compte rendu du TP6 — Conteneurisation de MaintAI avec Docker

**Groupe :** 7  
**Réalisé par :** HAZIME Sofia  
**Date :** 12 décembre 2026

## 1. Mise en place de l'environnement

L'objectif de ce TP est de conteneuriser l'application MaintAI à l'aide de Docker, puis de mettre en place une architecture composée de deux services avec Docker Compose : une API FastAPI et une interface utilisateur Streamlit.

Dans un premier temps, nous avons vérifié le bon fonctionnement de Docker à travers l'exécution de l'image `hello-world`.

```text
Hello from Docker!
Client 29.2.1 / Server 29.2.1
```

Les données, le modèle entraîné et le fichier de configuration étaient déjà disponibles dans l'environnement de travail.

La sortie initiale des tests du projet starter n'a pas été conservée dans ce compte rendu. Les résultats des tests finaux sont présentés dans la section 5.

## 2. Compréhension des concepts Docker

### 2.1. Différence entre une image et un conteneur

Une image Docker représente un environnement contenant le code source, les bibliothèques et les dépendances nécessaires au fonctionnement d'une application.

Un conteneur est une instance en cours d'exécution de cette image. Il dispose de son propre environnement d'exécution, de son système de fichiers et de son réseau.

### 2.2. Organisation des instructions du Dockerfile

L'installation des dépendances est effectuée avant la copie du code source afin d'optimiser le temps de construction de l'image.

Lorsqu'une modification concerne uniquement le code source, Docker peut réutiliser les couches précédemment construites, notamment celle correspondant à l'installation des dépendances.

### 2.3. Importance du versionnement des dépendances

Le modèle de Machine Learning a été entraîné avec la version 1.8.0 de scikit-learn.

Il est donc important de conserver cette même version dans l'environnement Docker afin de limiter les problèmes de compatibilité lors du chargement et de l'utilisation du modèle sérialisé.

### 2.4. Séparation des dépendances

Certaines bibliothèques sont principalement utilisées pendant les phases de développement et d'entraînement :

- MLflow : suivi des expérimentations et des entraînements.
- DVC : versionnement des données.
- Pytest : exécution des tests automatisés.

Les dépendances nécessaires au fonctionnement de l'API et de l'interface utilisateur sont regroupées dans le fichier `requirements-docker.txt`.

Cette séparation permet de limiter les dépendances embarquées dans l'image Docker.

## 3. Sprint 1 — Construction de l'image Docker

### 3.1. Création du Dockerfile

Le Dockerfile permet de définir les différentes étapes nécessaires à la construction de l'image MaintAI.

```dockerfile
# Définition de l'image de base
FROM python:3.11-slim

# Définition du répertoire de travail
WORKDIR /app

# Installation des dépendances
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# Copie du code source
COPY maintai ./maintai
COPY ui ./ui

# Configuration des variables d'environnement
ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

# Exposition du port de l'API
EXPOSE 8000

# Lancement du serveur FastAPI
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

L'utilisation de l'image `python:3.11-slim` permet de disposer d'un environnement Python relativement léger, contenant les éléments nécessaires à l'exécution de l'application.

### 3.2. Construction de l'image

La construction de l'image est réalisée avec la commande suivante :

```powershell
docker build -t maintai:0.4.0 .
```

### 3.3. Analyse du mécanisme de cache

| Opération | Temps de construction |
|---|---:|
| Première construction | 303,2 secondes |
| Reconstruction après modification du code | 2,8 secondes |

Les durées sont issues de l'ADR 005.

La taille de l'image vérifiée est de :

- 1,13 GB d'espace disque.
- 259 MB de contenu.

Lors de la reconstruction, certaines instructions apparaissent avec la mention `CACHED`, notamment celles liées à l'installation des dépendances.

Cette observation montre que Docker réutilise les couches dont le contenu n'a pas été modifié, ce qui réduit considérablement le temps de reconstruction.

## 4. Sprint 1 — Exécution du conteneur API

### 4.1. Lancement du conteneur

Le conteneur est lancé à partir de l'image `maintai:0.4.0` avec la commande suivante :

```powershell
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}/models:/app/models:ro" maintai:0.4.0
```

Cette commande permet de :

- Exécuter le conteneur en arrière-plan.
- Associer le port 8000 de la machine hôte au port 8000 du conteneur.
- Charger les variables d'environnement depuis le fichier `.env`.
- Monter le répertoire contenant le modèle en lecture seule.

Les essais présentés ci-dessous ont été réalisés sur le port hôte 8003, avec une configuration équivalente.

### 4.2. Vérification des endpoints

Les différents endpoints de l'API ont été testés afin de vérifier son fonctionnement ainsi que son mécanisme d'authentification.

| Test effectué | Résultat obtenu |
|---|---|
| GET `/health` | HTTP 200 — Modèle chargé |
| POST `/v1/predict` sans clé API | HTTP 401 — Accès non autorisé |
| POST `/v1/predict` avec une clé valide | HTTP 200 — Prédiction réussie |

La prédiction avec une clé valide a retourné le résultat suivant :

```json
{
  "failure_probability": 0.9475,
  "alert": true,
  "threshold": 0.3
}
```

La probabilité de panne est supérieure au seuil défini, ce qui entraîne le déclenchement d'une alerte.

### 4.3. Exécution sans montage du modèle

Un deuxième test consiste à lancer le conteneur sans monter le répertoire `models`.

Dans cette configuration, l'endpoint `/health` retourne :

```json
{
  "status": "ok",
  "model_loaded": false
}
```

L'API reste accessible, mais le modèle de Machine Learning n'est pas disponible.

Une demande de prédiction avec une clé valide retourne alors une erreur HTTP 503, indiquant que le service de prédiction est indisponible.

Ce test met en évidence l'importance du montage du modèle dans le conteneur.

### 4.4. Différence entre 127.0.0.1 et 0.0.0.0

Lorsque le serveur Uvicorn est configuré avec l'adresse `127.0.0.1`, il écoute uniquement sur l'interface locale du conteneur.

Par conséquent, une requête effectuée depuis la machine hôte vers `localhost:8002/health` ne reçoit pas de réponse HTTP.

L'utilisation de l'adresse `0.0.0.0` permet au serveur d'écouter sur toutes les interfaces réseau du conteneur et rend ainsi l'API accessible depuis l'extérieur à travers le port publié par Docker.

## 5. Sprint 2 — Orchestration avec Docker Compose

### 5.1. Configuration des services

Docker Compose permet de définir et de gérer plusieurs conteneurs à partir d'un seul fichier de configuration.

Dans notre projet, deux services sont nécessaires :

- Le service `api`, responsable du chargement du modèle et de la réalisation des prédictions.
- Le service `ui`, responsable de l'affichage de l'interface utilisateur Streamlit.

Le fichier `compose.yaml` est configuré de la manière suivante :

```yaml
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

### 5.2. Démarrage des services

Les deux services sont démarrés avec la commande suivante :

```powershell
docker compose up -d --build
```

La vérification de leur état est effectuée avec :

```powershell
docker compose ps
```

Les deux conteneurs apparaissent avec le statut `Up`.

| Conteneur | Port | Fonction |
|---|---:|---|
| tp6-api-1 | 8000 | API FastAPI |
| tp6-ui-1 | 8501 | Interface Streamlit |

### 5.3. Communication entre les conteneurs

La variable d'environnement `MAINTAI_API_URL` permet à l'interface Streamlit de communiquer avec le service API.

Sa valeur est définie comme suit :

```text
http://api:8000
```

Deux tests de communication ont été réalisés depuis le conteneur Streamlit.

**Test 1 : communication avec le nom du service**

```text
http://api:8000/health
```

Résultat :

```json
{
  "status": "ok",
  "model_loaded": true
}
```

**Test 2 : communication avec localhost**

```text
http://localhost:8000/health
```

Résultat :

```text
httpx.ConnectError: [Errno 111] Connection refused
```

Docker Compose met en place un réseau interne permettant aux services de communiquer en utilisant leurs noms.

Le nom `api` est donc automatiquement associé au conteneur FastAPI.

En revanche, `localhost` désigne le conteneur dans lequel la requête est exécutée. Depuis le conteneur Streamlit, cette adresse ne permet pas d'accéder directement au conteneur API.

### 5.4. Test de l'interface utilisateur

L'interface Streamlit est accessible depuis le navigateur à l'adresse suivante :

```text
http://localhost:8501
```

Après configuration de la clé API et soumission du relevé par défaut, l'application affiche une probabilité de panne d'environ 95 %.

Ce résultat permet de vérifier le bon fonctionnement de la communication entre l'interface utilisateur, l'API et le modèle de Machine Learning.

### 5.5. Arrêt des services

La commande suivante permet d'arrêter l'environnement Docker Compose :

```powershell
docker compose down
```

Elle supprime les conteneurs ainsi que le réseau associé au projet.

Cependant, l'image Docker, les données et le modèle présents sur la machine hôte restent disponibles.

### 5.6. Validation des tests automatisés

La suite de tests a été exécutée avec la commande suivante :

```powershell
python -m pytest
```

Résultat final :

```text
38 passed, 6 warnings in 155.73s (0:02:35)
```

L'ensemble des 38 tests a été validé. Aucun échec n'a été enregistré dans cette exécution.

## 6. Décision architecturale — ADR 005

La décision retenue consiste à séparer le code de l'application des données et du modèle de Machine Learning.

L'image Docker contient principalement :

- Le code source de l'application.
- L'environnement Python.
- Les bibliothèques et leurs versions.

Le modèle et les données sont fournis au moment de l'exécution à travers des montages en lecture seule.

Cette approche présente plusieurs avantages :

- Réduction du contenu embarqué dans l'image.
- Possibilité de remplacer le modèle sans reconstruire l'image.
- Protection des fichiers montés contre les modifications effectuées depuis les conteneurs.
- Meilleure séparation des responsabilités.

Il reste toutefois nécessaire de garantir la compatibilité du modèle avec les versions des bibliothèques installées dans le conteneur.

## 7. Questions de compréhension

### Question 1 — Comment les différents composants sont-ils intégrés dans les conteneurs ?

Le Dockerfile permet d'intégrer le code source et les dépendances dans l'image.

Lors de l'exécution, les montages permettent de rendre le modèle disponible pour l'API et les données accessibles à l'interface Streamlit.

Les variables sensibles, notamment la clé API, sont transmises à travers le fichier `.env`.

### Question 2 — Pourquoi ne faut-il pas intégrer la clé API directement dans l'image Docker ?

Une image Docker peut être distribuée, copiée ou publiée sur un registre.

Si la clé API est directement intégrée dans l'image, une personne ayant accès à celle-ci pourrait potentiellement la récupérer.

L'utilisation d'un fichier `.env` permet de séparer les informations sensibles du code source et de modifier la clé sans reconstruire l'image.

### Question 3 — Quelle est la différence entre les solutions utilisées dans les TP4, TP5 et TP6 ?

| TP | Technologie | Objectif |
|---|---|---|
| TP4 | Wheel Python | Distribution et installation du code Python |
| TP5 | MLflow et DVC | Suivi des expérimentations et versionnement des données |
| TP6 | Docker et Docker Compose | Reproductibilité de l'environnement et orchestration des services |

Ces technologies sont complémentaires et contribuent à la mise en place d'une démarche MLOps.

## 8. Versionnement et rendu Git

Les fichiers de configuration Docker ainsi que la documentation doivent être intégrés au dépôt Git.

Les éléments suivants ne doivent pas être versionnés :

- `.env`
- `models/model.joblib`
- `data/sensors.csv`
- `mlflow.db`

Ces fichiers sont exclus grâce à la configuration de `.gitignore`.

**Pull request :** lien à renseigner après sa création.

**Tag :** `tp6`, à créer après la fusion de la branche de travail.

## 9. Points restant à approfondir

Certains aspects peuvent être approfondis à la suite de ce TP, notamment :

- La gestion des secrets dans un environnement de production.
- L'optimisation de la taille des images Docker.
- La gestion de plusieurs versions d'un modèle de Machine Learning.
- Le déploiement des conteneurs dans un environnement distant.

## Conclusion

Ce TP nous a permis de comprendre les principes fondamentaux de la conteneurisation et de les appliquer à une application de Machine Learning.

Nous avons étudié la construction d'une image Docker, l'exécution d'un conteneur, la gestion des variables d'environnement, le montage des fichiers et la communication entre plusieurs services.

L'utilisation de Docker Compose permet de simplifier le déploiement de MaintAI en regroupant la configuration de l'API FastAPI et de l'interface Streamlit.

Cette démarche constitue une étape importante dans la mise en place d'une architecture MLOps reproductible, maintenable et facilement déployable.