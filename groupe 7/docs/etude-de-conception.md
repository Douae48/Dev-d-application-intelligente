# Mise à jour de conception

Le gestionnaire surveille le seul bureau Hog_office_Bill. Voir [les mesures](results.md), [la fiche du modèle](model_card.md), [les ADR](adr/) et [l'architecture actuelle](../README.md). Le cadrage initial est conservé ci-dessous.

# Étude de conception — EnergiCast

Groupe : Kouchih Douae, Sofia Hazime, Sara Hasnaoui · Version : brouillon · Date : 25/11/2026

**Module :** Développement et déploiement d’applications intelligentes  
**Sujet n°3 :** Prévision de la consommation électrique d’un bâtiment

## 1. Contexte et utilisateurs

- Utilisateur principal (un rôle précis) : le gestionnaire énergétique d’un bâtiment, chargé de suivre la consommation électrique et d’anticiper les pics de demande.
- Contexte : la consommation varie selon les horaires, les jours de la semaine, les conditions météorologiques et les usages du bâtiment. EnergiCast vise à faciliter son anticipation à partir de données historiques.
- Besoin : disposer d’une interface Streamlit permettant de consulter les indicateurs énergétiques, d’explorer les données et de demander des prévisions.

## 2. Problème et décision

- Décision que l’utilisateur prend avec le système : identifier les périodes de forte consommation attendue et décider de décaler certains usages non essentiels ou d’adapter les équipements, lorsque cela est possible.
- Fréquence : consultation quotidienne et actualisation horaire lorsque de nouveaux relevés sont disponibles.
- Coût d’une erreur, et pour qui : une sous-estimation peut empêcher le gestionnaire d’anticiper un pic et occasionner des coûts supplémentaires ; une surestimation peut entraîner des restrictions inutiles et affecter le confort des occupants. La décision finale reste humaine.

## 3. Approche par sous-problème

| Sous-problème | Approche (règles / ML / DL / LLM / RAG) | Pourquoi pas une approche plus simple |
|---|---|---|
| Nettoyage et validation des relevés | Règles : contrôle des types, doublons, valeurs manquantes et cohérence temporelle | Des règles déterministes suffisent ; aucun ML nécessaire. |
| Construction des variables temporelles | Règles : heure, jour, mois, retards et moyennes glissantes | Les transformations sont explicites et reproductibles. |
| Prévision de consommation | ML : régression linéaire, Random Forest, XGBoost | Une baseline naïve sera évaluée en premier ; les modèles plus complexes ne seront retenus que s’ils améliorent les résultats. |
| Détection des pics prévus | Règles : comparaison à un seuil configurable | Un seuil explicite est suffisant pour une alerte compréhensible. |
| Exploration et visualisation | Règles et statistiques descriptives | Les agrégations et graphiques répondent au besoin sans IA supplémentaire. |
| Assistance documentaire (bonus) | RAG : recherche documentaire et génération de réponses sourcées | Une FAQ statique est plus simple mais moins flexible pour des questions variées. Le RAG reste optionnel. |

## 4. Données

| Jeu de données | Source et licence | Volume | Données personnelles ? |
|---|---|---|---|
| Consommation électrique horaire — Building Data Genome Project 2 (candidat) | https://github.com/buds-lab/building-data-genome-project-2 — licence à vérifier avant utilisation | À mesurer après sélection d’un bâtiment et contrôle des relevés | A priori non : mesures agrégées du bâtiment ; à vérifier. |
| Données météorologiques associées (candidat) | Même projet — licence et disponibilité à vérifier | À mesurer après jointure temporelle | A priori non. |
| Guide d’efficacité énergétique (optionnel) | Document public à sélectionner ; droits de réutilisation à vérifier | À déterminer | Non attendu ; à contrôler. |

La variable cible sera la consommation électrique horaire (kWh, sous réserve de vérification des unités). Les variables candidates sont la température extérieure, l’heure, le jour de la semaine, le mois, les consommations passées à 1, 24 et 168 heures et la moyenne des 24 heures précédentes. Les données seront triées chronologiquement ; les variables seront calculées uniquement à partir des informations disponibles au moment de la prévision.

## 5. Métriques, baseline et critères d’acceptation

- Baseline et son score : prévision naïve saisonnière, égale à la consommation observée à la même heure la veille. Score MAE et RMSE à calculer après préparation des données. Aucun résultat expérimental n’est encore disponible.
- Métrique principale, et pourquoi : MAE (erreur absolue moyenne), exprimée en kWh, facilement interprétable par le gestionnaire. RMSE et R² seront également calculés pour compléter l’évaluation.
- Critères d’acceptation proposés :
  - Réduire la MAE d’au moins 10 % par rapport à la baseline sur le jeu de test chronologique, pour la prévision à une heure. Ce seuil est un objectif initial à valider, pas un résultat acquis.
  - Utiliser un découpage chronologique de 70 % pour l’entraînement, 15 % pour la validation et 15 % pour le test, sans fuite de données.
  - Retourner des prévisions finies et non négatives pour les entrées valides.
  - Obtenir une réponse HTTP 200 pour une prédiction valide et authentifiée, 401 pour une clé absente ou incorrecte, 422 pour des entrées invalides et 503 si le modèle est indisponible.
  - Afficher les prévisions et gérer les erreurs de l’API dans Streamlit ; réussir l’ensemble des tests automatisés définis pour le projet.

## 6. Architecture prévue

```text
Données historiques + météo
           |
           v
Nettoyage et feature engineering
           |
           v
Entraînement et évaluation ML
           |
           v
Modèle sauvegardé (Joblib)
           |
           v
API FastAPI (port 8000)
           ^
           | HTTP / JSON + X-API-Key
           v
Interface Streamlit (port 8501)
```

Le pipeline d’entraînement sera distinct du service de prédiction. FastAPI chargera le modèle et validera les entrées avec Pydantic. Les endpoints prévus sont `/health`, `/v1/predict`, `/v1/forecast`, `/v1/metrics` et `/v1/model-info`. Streamlit utilisera un client HTTPX côté serveur et proposera un tableau de bord, une exploration des données, une page de prévisions et une page de performances. La prévision à une heure constitue le périmètre initial ; une extension à 24 heures utilisera une stratégie multi-horizon ou récursive évaluée séparément, sans employer de consommations futures réelles. Les données météo futures ne seront utilisées que si elles sont disponibles sous forme de prévisions au moment de l’inférence.

Docker Compose permettra de lancer les services. GitHub Actions exécutera les tests. Les secrets seront fournis par variables d’environnement. Un module RAG indépendant pourra être ajouté après validation du socle obligatoire.

## 7. Choix technologiques

| Technologie | Justification |
|---|---|
| Python, Pandas, NumPy | Préparation reproductible des données et calcul des variables temporelles. |
| Scikit-learn, XGBoost | Comparaison de modèles de régression classiques, sans complexité inutile du Deep Learning. |
| Joblib | Sauvegarde du pipeline et du modèle entraîné. |
| FastAPI, Pydantic, Uvicorn | API REST, validation des entrées et documentation OpenAPI automatique. |
| Streamlit, Plotly | Interface interactive Python, sans développement JavaScript dédié. |
| HTTPX | Communication entre Streamlit et FastAPI ; client injectable pour les tests. |
| Pytest, Streamlit AppTest | Tests unitaires, API et interface. |
| uv, pyproject.toml | Gestion des dépendances et packaging reproductible. |
| Docker, Docker Compose | Isolation et lancement coordonné des services. |
| Git, GitHub, GitHub Actions | Collaboration, pull requests et intégration continue. |
| RAG et index documentaire (optionnel) | Réponses fondées sur un guide énergétique avec citations ; choix de l’outil et du LLM à confirmer. |

## 8. Risques, éthique, confidentialité

| Risque | Mesure de prévention |
|---|---|
| Fuite de données temporelles | Découpage chronologique, transformations ajustées sur l’entraînement, exclusion des informations futures indisponibles. |
| Données manquantes ou anomalies | Contrôles de qualité et traitement documenté des valeurs manquantes. |
| Prévisions incorrectes ou dérive du modèle | Suivi des erreurs, comparaison à la baseline et réévaluation périodique. |
| Décisions énergétiques inadaptées | Présenter les prévisions comme une aide à la décision, sans commande automatique des équipements. |
| Déduction indirecte de l’occupation | Limiter les données collectées aux mesures nécessaires et contrôler les accès. |
| Exposition des secrets ou accès non autorisé | Clé API, fichier `.env` exclu de Git, HTTPS en cas de déploiement distant. |
| Réponses RAG incorrectes (si activé) | Citations, vérification des sources et indication lorsque les documents ne permettent pas de répondre. |

## 9. Limites et hors périmètre

- Le périmètre initial concerne un seul bâtiment et une prévision à une heure ; l’horizon de 24 heures est une extension envisagée.
- La généralisation à d’autres bâtiments ou climats n’est pas garantie sans validation supplémentaire.
- Le projet ne prévoit pas l’installation de capteurs physiques, le pilotage automatique des équipements ni la facturation électrique.
- Les événements exceptionnels et les changements d’usage peuvent réduire la précision du modèle.
- Le RAG est un bonus et ne conditionne pas la livraison du système de prévision.
- Le dataset, sa licence, son volume exact, les performances mesurées et les critères définitifs seront confirmés pendant la réalisation.
