# ADR 005 — Conteneurisation de MaintAI et externalisation du modèle

**Date :** 09/12/2026  
**Groupe :** 7  
**Auteur :** HAZIME Sofia  
**Statut :** Décision retenue

## 1. Contexte

Dans le cadre du déploiement de MaintAI, il est nécessaire de disposer d'un environnement d'exécution reproductible et indépendant de la configuration de la machine hôte.

L'utilisation de Docker permet de standardiser cet environnement en regroupant le code source et les dépendances nécessaires au fonctionnement de l'application.

Cependant, le modèle de Machine Learning, les données et les informations sensibles doivent pouvoir évoluer indépendamment de l'image Docker.

Il convient donc de définir une stratégie permettant de faciliter leur gestion tout en garantissant la maintenabilité et la sécurité de l'application.

## 2. Options étudiées

### Option 1 — Intégration du modèle dans l'image Docker

Cette approche consiste à intégrer directement le modèle entraîné dans l'image lors de sa construction.

**Avantages :**

- Obtention d'une image autonome.
- Simplification du déploiement.
- Association directe du modèle à une version de l'image.

**Inconvénients :**

- Augmentation de la taille de l'image Docker.
- Reconstruction de l'image après chaque réentraînement.
- Dépendance entre le cycle de vie du modèle et celui de l'application.

### Option 2 — Externalisation du modèle à l'aide d'un volume

Cette approche consiste à conserver le modèle sur la machine hôte et à le rendre accessible au conteneur grâce à un montage Docker.

**Avantages :**

- Séparation du code source et du modèle.
- Mise à jour du modèle sans reconstruction de l'image.
- Réduction de la taille de l'image.
- Gestion indépendante des versions du modèle.

**Inconvénients :**

- Nécessité de disposer du modèle lors du démarrage du conteneur.
- Dépendance à la disponibilité des fichiers externes.
- Vérification nécessaire de la compatibilité entre le modèle et les bibliothèques installées.

## 3. Décision architecturale

La deuxième option a été retenue afin de séparer les différents composants de MaintAI et de faciliter leur évolution.

### 3.1. Gestion du modèle

Le modèle entraîné est monté dans le conteneur API à l'aide du volume suivant :

```yaml
./models:/app/models:ro
```

L'option `ro` permet de rendre le modèle accessible en lecture seule et d'empêcher sa modification depuis le conteneur.

### 3.2. Gestion des données

Les données nécessaires à l'interface Streamlit sont également externalisées et montées en lecture seule :

```yaml
./data:/app/data:ro
```

### 3.3. Gestion des informations sensibles

La clé API est définie dans le fichier `.env` et injectée au moment du démarrage du conteneur.

Cette approche évite d'intégrer les informations sensibles directement dans l'image Docker et permet de modifier la clé sans reconstruire l'image.

### 3.4. Optimisation du contexte de construction

Le fichier `.dockerignore` permet d'exclure les éléments inutiles ou sensibles du contexte de construction, notamment :

- Les données et les modèles entraînés.
- Le fichier `.env`.
- Les environnements virtuels Python.
- Les fichiers temporaires et les caches.
- Les fichiers de suivi MLflow et DVC.

### 3.5. Optimisation du cache Docker

Les dépendances sont installées avant la copie du code source dans le Dockerfile.

Cette organisation permet de réutiliser les couches Docker existantes lorsque seules les sources de l'application sont modifiées.

## 4. Conséquences de la décision

### 4.1. Conséquences positives

La solution retenue apporte plusieurs améliorations :

- Une meilleure séparation des responsabilités.
- Une maintenance simplifiée de l'application.
- Une mise à jour indépendante du modèle.
- Une meilleure reproductibilité de l'environnement d'exécution.
- Une réduction du contenu embarqué dans l'image.
- Une protection des fichiers montés contre les modifications depuis les conteneurs.

L'utilisation du cache Docker permet également d'améliorer les performances de construction.

| Opération | Durée relevée |
|---|---:|
| Première construction de l'image | 303,2 secondes |
| Reconstruction après modification du code | 2,8 secondes |

Cette différence s'explique par la réutilisation des couches Docker dont les instructions et les fichiers associés n'ont pas été modifiés.

### 4.2. Contraintes et risques

L'externalisation du modèle implique que celui-ci soit disponible au moment du démarrage du conteneur.

En l'absence du montage du répertoire `models`, l'API reste accessible, mais l'endpoint `/health` indique :

```json
{
  "status": "ok",
  "model_loaded": false
}
```

Les demandes de prédiction ne peuvent alors pas être traitées.

Il est également nécessaire de garantir :

- La compatibilité du modèle avec la version de scikit-learn installée.
- La disponibilité des données et du modèle sur la machine hôte.
- La gestion sécurisée des clés API.
- La cohérence entre les versions du modèle et les dépendances utilisées.

## 5. Orchestration avec Docker Compose

Docker Compose permet de centraliser la configuration et le déploiement des deux services de MaintAI :

- **API :** chargement du modèle et traitement des demandes de prédiction.
- **UI :** interface utilisateur Streamlit.

Les deux conteneurs communiquent à travers un réseau interne créé par Docker Compose.

L'interface Streamlit accède ainsi à l'API en utilisant directement le nom du service :

```text
http://api:8000
```

Cette architecture facilite le démarrage, l'arrêt et la gestion des différents composants de l'application.

## 6. Conclusion

L'externalisation du modèle, des données et des secrets constitue une solution adaptée aux besoins de MaintAI.

Cette décision permet de rendre l'application plus modulaire, maintenable et reproductible, tout en facilitant son évolution.

Associée à Docker Compose, cette architecture constitue une base solide pour le déploiement d'une application de Machine Learning dans une démarche MLOps.