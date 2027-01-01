# Fiche modèle • EnergiCast

## Usage et identité
Random Forest optimisé, livraison initiale identifiée par SHA-256 `29cd9c5ea43ff72e14d6c12d64d02a47d33f6c8e02d8dac3b128a549107f5852`. La version numérique dépend du registre. Consulter GET /v1/model/info pour la version chargée. L’import de l’artefact historique est distingué du réentraînement.

Prévision horaire d’électricité du bureau Hog_office_Bill pour un gestionnaire énergétique. Aide à l’anticipation des pointes. Pilotage automatique, facturation et généralisation à d’autres bâtiments exclus.

## Données et entraînement
Building Data Genome Project 2, site Hog, 2016–2017. Attribution, transformations et licence dans [NOTICE](../NOTICE.md). Les quatre températures manquantes ont été imputées. Historique de 168 h et température cible donnent 23 variables (calendrier cyclique, retards, moyennes et écarts-types décalés). Validation chronologique, grille de candidats puis réajustement sur 14 769 lignes antérieures au test. Voir [paramètres](../models/metrics.json) et [classement](../models/candidate_ranking.csv).

## Résultats et risques
Voir [résultats](results.md). La météo observée rend le test conditionnel à une bonne connaissance de la température. Les erreurs varient avec les usages, les périodes de fermeture et les saisons. Une pointe manquée peut retarder une action. Confirmer toute décision humaine avec les relevés. Les historiques peuvent révéler des habitudes d’occupation, restreindre leur accès.

## Surveillance
Contrôler la dérive, les capteurs et la MAE récente. Déclencher une revue en cas d’anomalie, sans promotion automatique. [Procédure](operations.md).
