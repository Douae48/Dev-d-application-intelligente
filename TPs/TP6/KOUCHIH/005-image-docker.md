# ADR 005 : Conteneurisation de MaintAI et séparation du modèle de l'image Docker

Date : 09/12/2026 · Auteurs : Groupe 7

## Contexte

MaintAI doit être déployable dans un environnement reproductible,
indépendamment de la configuration de la machine hôte.
Le modèle entraîné, les données et les secrets doivent pouvoir
être gérés indépendamment de l'image Docker.

## Options étudiées

1. Intégrer le modèle dans l'image Docker :
   - Avantages : image autonome, déploiement simplifié et modèle
     directement associé à une version de l'image.
   - Inconvénients : augmentation de la taille de l'image et
     reconstruction nécessaire après chaque réentraînement du modèle.

2. Monter le modèle depuis un dossier externe :
   - Avantages : séparation du code et du modèle, mise à jour du
     modèle sans reconstruction de l'image et image plus légère.
   - Inconvénients : nécessité de fournir le modèle au lancement
     et de vérifier sa compatibilité avec les dépendances installées.

## Décision

Nous retenons la deuxième option : le modèle est monté au lancement
dans le conteneur API avec le volume ./models:/app/models:ro.

Les données sont également montées en lecture seule dans le
conteneur Streamlit avec ./data:/app/data:ro.

La clé API est injectée au lancement à partir du fichier .env,
sans être intégrée à l'image Docker.

Le fichier .dockerignore exclut les données, les modèles,
les secrets, les environnements virtuels, les caches et les
fichiers de suivi MLflow et DVC.

Les dépendances nécessaires à l'inférence sont installées
avant la copie du code afin de bénéficier du cache Docker.

## Conséquences

Cette décision facilite la mise à jour du modèle sans reconstruire
l'image, améliore la reproductibilité du déploiement et limite
la présence de fichiers inutiles ou confidentiels dans l'image.

Le montage en lecture seule protège les données et le modèle
contre les modifications depuis les conteneurs.

Le premier build a duré 303,2 secondes, tandis que le build
après modification du code a duré seulement 2,8 secondes
grâce à la réutilisation des couches Docker en cache.

Cependant, le modèle doit être disponible au lancement.
Sans montage du dossier models, l'API démarre mais indique
model_loaded=false et refuse les demandes de prédiction.

Il faudra également surveiller la compatibilité du modèle avec
la version de scikit-learn installée, la disponibilité des fichiers
externes et la gestion sécurisée des secrets.

Docker Compose facilite enfin le déploiement des deux services
et leur communication grâce au réseau interne et au nom
de service api.