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