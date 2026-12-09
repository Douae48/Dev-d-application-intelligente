# ADR 005 : Conteneurisation de MaintAI et externalisation du modèle

**Date :** 09/12/2026  
**Auteurs :** Groupe 7 — HAZIME Sofia

## Contexte

MaintAI nécessite un environnement d'exécution stable et reproductible, quelle que soit la configuration de la machine utilisée.

La conteneurisation avec Docker doit permettre de séparer le code de l'application, le modèle entraîné, les données et les informations sensibles afin de simplifier leur gestion et leur maintenance.

## Options étudiées

### 1. Intégrer le modèle dans l'image Docker

- **Avantages :** disposer d'une image autonome, faciliter le déploiement et associer le modèle à une version précise de l'image.
- **Inconvénients :** augmenter la taille de l'image et devoir la reconstruire à chaque modification ou réentraînement du modèle.

### 2. Conserver le modèle dans un répertoire externe

- **Avantages :** dissocier le modèle du code source, permettre sa mise à jour sans reconstruire l'image et réduire la taille de cette dernière.
- **Inconvénients :** assurer la disponibilité du modèle au démarrage et vérifier sa compatibilité avec les dépendances installées.

## Décision

Nous avons choisi la deuxième approche, qui consiste à conserver le modèle en dehors de l'image Docker.

Le modèle est accessible depuis le conteneur API grâce au montage en lecture seule suivant :

`./models:/app/models:ro`

Les données nécessaires à Streamlit sont également accessibles à travers un montage en lecture seule :

`./data:/app/data:ro`

La clé API est fournie au démarrage du conteneur par l'intermédiaire du fichier `.env`, afin de ne pas exposer les informations sensibles dans l'image.

Le fichier `.dockerignore` permet d'exclure du contexte de construction les modèles, les données, les secrets, les environnements virtuels, les caches et les fichiers liés à MLflow et DVC.

L'installation des dépendances est réalisée avant la copie du code source afin d'exploiter efficacement le mécanisme de cache de Docker.

## Conséquences

Cette solution offre davantage de flexibilité dans la gestion du modèle et facilite la maintenance de MaintAI. Elle permet également de réduire la taille de l'image et d'améliorer la reproductibilité de l'environnement d'exécution.

Les montages en lecture seule empêchent les conteneurs de modifier les fichiers du modèle et des données présents sur la machine hôte.

La construction initiale de l'image a nécessité 303,2 secondes, contre 2,8 secondes après une modification du code source. Cette réduction du temps de construction est rendue possible par la réutilisation des couches Docker en cache.

Toutefois, cette architecture impose la présence du modèle au démarrage du conteneur. Si le répertoire `models` n'est pas monté, l'API reste accessible, mais retourne `model_loaded=false` et ne peut pas réaliser de prédictions.

Il est donc nécessaire de garantir la disponibilité des fichiers externes, la compatibilité du modèle avec scikit-learn et la protection des informations sensibles.

Enfin, Docker Compose simplifie l'exécution des services FastAPI et Streamlit. Leur communication repose sur un réseau interne permettant à l'interface d'accéder à l'API via le nom du service `api`.