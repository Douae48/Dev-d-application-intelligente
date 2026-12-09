# ADR 000 : Choix du modèle de prédiction des pannes

Date : 09/12/2026 · Auteurs : sara hasnaoui

## Contexte

MaintAI doit prédire les pannes à partir de quatre relevés de capteurs
et fournir une probabilité exploitable par l'API et les interfaces.
Comme l'objectif principal est de limiter les pannes non détectées,
la décision doit prendre en compte le rappel autant que la précision,
tout en restant suffisamment simple pour être entraînée, enregistrée
et déployée dans un environnement léger.

## Options étudiées

1. Régression logistique avec normalisation :
   - Avantages : entraînement rapide, modèle interprétable, faible
     coût d'inférence et probabilités directement utilisables.
   - Inconvénients : peut sous-estimer les relations non linéaires
     entre les variables.

2. Forêt aléatoire :
   - Avantages : peut modéliser des relations non linéaires et gérer
     des interactions complexes entre les relevés.
   - Inconvénients : modèle plus volumineux, entraînement plus
     coûteux et comportement plus difficile à expliquer.

3. Classificateur majoritaire factice :
   - Avantages : sert de référence simple et fournit une baseline
     minimale.
   - Inconvénients : ne prédit aucune panne et obtient donc un rappel
     nul sur les cas positifs.

## Décision

Nous retenons la régression logistique dans un pipeline contenant
également la standardisation des quatre variables. Le seuil d'alerte
par défaut est fixé à 0,3 afin de privilégier la détection des pannes.

Sur le jeu d'essai de 1 000 relevés, ce modèle atteint une exactitude
de 0,904, un rappel de 0,750 et une précision de 0,622. La baseline
majoritaire atteint une exactitude de 0,864 mais un rappel de 0.

Le modèle est sauvegardé avec Joblib avec les noms des variables,
la version du modèle, le seuil d'alerte et la version de scikit-learn
dans model_info.json. Cette décision répond à la contrainte d'un
déploiement simple tout en offrant une amélioration nette sur la
détection des pannes.

## Conséquences

Cette décision facilite un entraînement reproductible, une inférence
rapide et une explication simple des décisions du système.
Elle permet aussi de remplacer ou mettre à jour le modèle sans modifier
les interfaces, tant que le contrat d'entrée reste identique.

Le seuil bas réduit les pannes non détectées, mais augmente le risque
d'alertes fausses positives et peut solliciter davantage les équipes
de maintenance.

Il faudra surveiller les métriques à chaque réentraînement,
particulièrement le rappel et la précision, comparer les nouvelles
versions à la baseline et à la forêt aléatoire, et conserver une
version compatible de scikit-learn. Les données nouvelles devront
également être vérifiées pour éviter une dérive des relevés.
