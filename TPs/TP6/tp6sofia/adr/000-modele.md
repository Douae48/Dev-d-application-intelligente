# ADR 005 : Conteneurisation de MaintAI et externalisation du modèle

Date : 09/12/2026 · Auteurs : Groupe 7 — HAZIME Sofia

## Contexte

MaintAI doit disposer d'un environnement d'exécution reproductible, indépendant de la configuration de la machine hôte. Le modèle entraîné, les données et les informations sensibles doivent pouvoir évoluer indépendamment de l'image Docker.

## Options étudiées

1. **Intégrer le modèle dans l'image Docker :** cette solution permet d'obtenir une image autonome et simplifie le déploiement. Cependant, elle augmente la taille de l'image et nécessite sa reconstruction après chaque réentraînement du modèle.

2. **Externaliser le modèle à l'aide d'un volume Docker :** cette solution permet de réduire la taille de l'image et de mettre à jour le modèle indépendamment du code source. En revanche, elle nécessite la disponibilité du modèle au démarrage et sa compatibilité avec les dépendances installées.

## Décision

Nous retenons la deuxième option, car elle permet de mettre à jour le modèle sans reconstruire l'image Docker.

Le modèle et les données sont montés en lecture seule dans leurs conteneurs respectifs avec `./models:/app/models:ro` et `./data:/app/data:ro`.

La clé API est injectée au démarrage depuis le fichier `.env`. Le fichier `.dockerignore` exclut les fichiers inutiles et sensibles du contexte de construction. Les dépendances sont installées avant la copie du code source afin de bénéficier du cache Docker.

## Conséquences

Cette décision facilite la maintenance, la mise à jour du modèle et la reproductibilité du déploiement. Les montages en lecture seule protègent également les fichiers contre les modifications depuis les conteneurs.

Grâce au cache Docker, le temps de construction est passé de 303,2 secondes à 2,8 secondes après modification du code source.

Cependant, l'absence du modèle empêche l'API d'effectuer des prédictions. Il faudra donc surveiller la disponibilité des fichiers externes, la compatibilité du modèle avec scikit-learn et la sécurité des informations sensibles.

Enfin, Docker Compose simplifie le déploiement et la communication entre les services FastAPI et Streamlit grâce à son réseau interne.