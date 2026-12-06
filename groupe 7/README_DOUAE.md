# EnergiCast — Rapport de contribution individuelle

## 1. Présentation générale

| Information | Description |
|---|---|
| Projet | EnergiCast |
| Groupe | 7 |
| Étudiante | Douae Kouchih |
| Établissement | EMSI |
| Formation | 5e année — Intelligence Artificielle et Data Science |
| Module | Développement d'applications intelligentes |
| Responsabilité | Data & Machine Learning |
| Branche Git | feature/g7-douae-ml |
| Date | 6 décembre 2026 |

## 2. Présentation du projet

EnergiCast est une application intelligente destinée à la prédiction et à l'analyse de la consommation électrique d'un bâtiment.

Le projet vise à exploiter les données historiques de consommation, les informations météorologiques et les caractéristiques temporelles afin d'anticiper les besoins énergétiques.

L'application s'articule autour de trois composants :

- Un moteur de prédiction Machine Learning.
- Un Backend FastAPI.
- Une interface Streamlit accompagnée d'un assistant intelligent.

## 3. Répartition des responsabilités

| Membre | Responsabilité |
|---|---|
| Douae Kouchih | Data, analyse exploratoire, Feature Engineering, Machine Learning, évaluation et prédiction |
| Sofia Hazime | Backend FastAPI et déploiement |
| Sara Hasnaoui | Interface Streamlit et assistant intelligent |

Ma contribution concerne l'ensemble du pipeline Data & Machine Learning, depuis l'analyse des données brutes jusqu'à la mise à disposition d'un modèle exploitable par le Backend.

## 4. Objectifs de ma contribution

- Analyser et comprendre les données énergétiques.
- Sélectionner un bâtiment présentant des données exploitables.
- Nettoyer et préparer les données.
- Étudier les comportements temporels de consommation.
- Construire des variables prédictives pertinentes.
- Respecter la chronologie des séries temporelles.
- Comparer plusieurs modèles de régression.
- Optimiser les hyperparamètres.
- Sélectionner et sauvegarder le meilleur modèle.
- Développer une fonction de prédiction à une heure.
- Développer une prévision récursive jusqu'à 24 heures.
- Évaluer la robustesse et les limites du modèle.
- Développer des tests unitaires.
- Documenter l'intégration avec les autres composants.

## 5. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Développement du pipeline |
| Pandas | Manipulation et nettoyage des données |
| NumPy | Calcul numérique |
| Scikit-learn | Modélisation, validation et évaluation |
| XGBoost | Modèle de régression alternatif |
| Matplotlib | Visualisation |
| Seaborn | Analyse statistique et visualisation |
| Plotly | Visualisation interactive |
| Joblib | Sérialisation du modèle |
| Pytest | Tests unitaires |
| Jupyter Notebook | Analyse exploratoire et évaluation |
| uv | Gestion de l'environnement Python |
| Git et GitHub | Gestion des versions et collaboration |
| Visual Studio Code | Environnement de développement |

## 6. Architecture du pipeline Data & ML

```text
Building Data Genome 2
          |
          v
Analyse et selection du batiment
          |
          v
Nettoyage et fusion meteorologique
          |
          v
Analyse exploratoire EDA
          |
          v
Feature Engineering
          |
          v
Decoupage chronologique 70/15/15
          |
          v
Evaluation des baselines
          |
          v
Entrainement des modeles
          |
          v
Optimisation des hyperparametres
          |
          v
Selection du meilleur modele
          |
          v
Reentrainement Train + Validation
          |
          v
Evaluation finale sur Test
          |
          v
Sauvegarde Joblib
          |
          v
Prediction H+1 / Prevision H+24
          |
          v
Integration Backend FastAPI
```

## 7. Source des données

Le projet utilise le dataset Building Data Genome 2 (BDG2).

Trois fichiers principaux ont été exploités.

| Fichier | Nombre de lignes | Nombre de colonnes |
|---|---:|---:|
| electricity.csv | 17 544 | 1 579 |
| metadata.csv | 1 636 | 32 |
| weather.csv | 331 166 | 10 |

Les données électriques couvrent la période du 1er janvier 2016 au 31 décembre 2017, avec une fréquence horaire.

### Analyse initiale de la qualité

| Fichier | Valeurs manquantes |
|---|---:|
| electricity.csv | 1 312 095 |
| metadata.csv | 28 173 |
| weather.csv | 652 836 |

Aucun doublon de lignes n'a été identifié dans les trois fichiers lors de l'analyse initiale.

Les timestamps électriques, les identifiants de bâtiments dans les métadonnées et les clés temporelles météorologiques ont également été contrôlés.

## 8. Sélection du bâtiment

Le fichier électrique contient les consommations de 1 578 bâtiments.

Parmi eux, 373 bâtiments disposent d'un historique électrique sans valeurs manquantes.

Après analyse de la qualité des séries temporelles, le bâtiment suivant a été retenu :

| Caractéristique | Valeur |
|---|---|
| Identifiant | Hog_office_Bill |
| Site | Hog |
| Type | Office |
| Surface | 13 375,5 m² |
| Observations électriques | 17 544 |
| Valeurs manquantes électriques | 0 |
| Consommations négatives | 0 |
| Consommations nulles | 0 |
| Fréquence | Horaire |

Le choix de ce bâtiment permet de travailler sur une série temporelle complète, sans imputation des consommations électriques.

## 9. Nettoyage et préparation des données

Les opérations réalisées sont les suivantes :

1. Conversion des timestamps au format datetime.
2. Vérification de l'ordre chronologique.
3. Vérification des doublons.
4. Sélection du bâtiment.
5. Sélection des données météorologiques du site Hog.
6. Fusion des données électriques et météorologiques.
7. Traitement des températures manquantes.
8. Vérification de la continuité horaire.
9. Contrôle des valeurs numériques.
10. Sauvegarde du dataset nettoyé.

### Traitement des données météorologiques

Le site Hog dispose de 17 542 observations météorologiques.

Après fusion avec les consommations électriques, quatre températures étaient manquantes :

- Deux températures manquantes dans les données météorologiques.
- Deux timestamps météorologiques absents.

Ces valeurs ont été traitées par propagation de la dernière température connue (forward fill).

Cette méthode permet d'éviter l'utilisation d'informations météorologiques futures lors de l'imputation.

Une colonne temperature_imputed permet d'identifier les observations concernées.

### Dataset final nettoyé

Fichier :

`data/processed/energicast_clean.csv`

| Indicateur | Valeur |
|---|---:|
| Observations | 17 544 |
| Colonnes | 4 |
| Valeurs manquantes | 0 |
| Doublons temporels | 0 |
| Températures imputées | 4 |

Colonnes disponibles :

- timestamp
- electricity_kwh
- temperature
- temperature_imputed

## 10. Analyse exploratoire des données

L'analyse exploratoire est disponible dans :

`notebooks/01_eda.ipynb`

### 10.1. Statistiques descriptives

| Indicateur | Valeur |
|---|---:|
| Consommation totale | 5 102 689,78 kWh |
| Consommation horaire moyenne | 290,85 kWh |
| Écart-type | 95,28 kWh |
| Minimum | 85,275 kWh |
| Maximum | 595,904 kWh |

### 10.2. Analyse des anomalies

La méthode IQR n'a détecté aucune valeur électrique aberrante selon les seuils calculés.

Cependant, deux périodes de consommation presque constante ont été identifiées.

| Période | Durée |
|---|---:|
| 06/01/2017 au 17/01/2017 | 269 heures |
| 10/02/2017 au 01/03/2017 | 458 heures |
| Total | 727 heures |

Ces périodes représentent environ 4,14 % des observations.

Elles ont été conservées, car aucune preuve suffisante ne permettait de conclure qu'il s'agissait de mesures incorrectes.

### 10.3. Profil horaire

La consommation moyenne maximale est observée à 15 heures.

| Indicateur | Valeur |
|---|---:|
| Heure de consommation maximale | 15h |
| Consommation moyenne maximale | 339,83 kWh |
| Heure de consommation minimale | 5h |
| Consommation moyenne minimale | 255,51 kWh |

### 10.4. Profil hebdomadaire

| Période | Consommation moyenne |
|---|---:|
| Jours ouvrables | 304,01 kWh |
| Week-end | 258,21 kWh |

La consommation moyenne diminue d'environ 15,06 % pendant le week-end.

### 10.5. Profil saisonnier

| Saison | Consommation moyenne |
|---|---:|
| Hiver | 227,59 kWh |
| Printemps | 256,29 kWh |
| Été | 387,51 kWh |
| Automne | 290,99 kWh |

La consommation est particulièrement élevée pendant l'été.

### 10.6. Relation entre température et consommation

| Indicateur | Valeur |
|---|---:|
| Corrélation de Pearson | 0,7222 |
| Corrélation de Spearman | 0,7504 |

Ces résultats indiquent une association positive importante entre la température et la consommation électrique.

L'analyse graphique suggère également une relation non linéaire.

### 10.7. Autocorrélation temporelle

| Retard | Autocorrélation |
|---|---:|
| 1 heure | 0,9801 |
| 2 heures | 0,9435 |
| 3 heures | 0,8995 |
| 6 heures | 0,7609 |
| 12 heures | 0,5971 |
| 24 heures | 0,8545 |
| 48 heures | 0,7388 |
| 72 heures | 0,7056 |
| 168 heures | 0,8188 |
| 336 heures | 0,7881 |

Ces résultats ont motivé l'utilisation de variables retardées et de statistiques glissantes.

## 11. Feature Engineering

Le Feature Engineering est implémenté dans :

`energicast/features.py`

La configuration des variables est centralisée dans :

`energicast/config.py`

Au total, 23 variables prédictives ont été construites.

### 11.1. Variables météorologiques

- temperature

### 11.2. Variables calendaires

- hour
- day_of_week
- month
- is_weekend

### 11.3. Encodages cycliques

- hour_sin
- hour_cos
- day_sin
- day_cos
- month_sin
- month_cos

Les encodages cycliques permettent de représenter la continuité entre les périodes temporelles, notamment entre 23h et 0h ou entre décembre et janvier.

### 11.4. Variables retardées

- lag_1
- lag_2
- lag_3
- lag_24
- lag_48
- lag_168

Ces variables représentent les consommations observées aux heures précédentes.

### 11.5. Statistiques glissantes

- rolling_mean_3
- rolling_mean_24
- rolling_mean_168
- rolling_std_3
- rolling_std_24
- rolling_std_168

Les statistiques glissantes sont calculées exclusivement à partir des consommations précédant l'heure cible.

Un décalage shift(1) est appliqué avant les calculs glissants afin d'éviter l'inclusion de la consommation cible.

### 11.6. Dataset enrichi

Fichier :

`data/processed/energicast_features.csv`

| Indicateur | Valeur |
|---|---:|
| Observations initiales | 17 544 |
| Observations retirées pour les retards | 168 |
| Observations finales | 17 376 |
| Variables prédictives | 23 |
| Colonnes totales | 25 |
| Valeurs manquantes | 0 |

Les 25 colonnes comprennent le timestamp, la variable cible et les 23 variables prédictives.

## 12. Découpage chronologique

Le découpage est implémenté dans :

`energicast/split.py`

Un découpage chronologique a été utilisé afin de respecter la nature temporelle des données.

| Ensemble | Observations | Pourcentage |
|---|---:|---:|
| Train | 12 163 | 70 % |
| Validation | 2 606 | 15 % |
| Test | 2 607 | 15 % |
| Total | 17 376 | 100 % |

### Périodes

| Ensemble | Début | Fin |
|---|---|---|
| Train | 08/01/2016 00:00 | 28/05/2017 18:00 |
| Validation | 28/05/2017 19:00 | 14/09/2017 08:00 |
| Test | 14/09/2017 09:00 | 31/12/2017 23:00 |

Aucun mélange aléatoire des observations n'a été effectué.

Les ensembles ne présentent aucun chevauchement temporel.

Le jeu de validation est utilisé pour comparer et sélectionner les modèles. Le jeu de test est réservé à l'évaluation finale des modèles.

L'analyse exploratoire initiale a néanmoins porté sur l'ensemble de la période historique. Le jeu de test n'est donc pas totalement indépendant de cette exploration descriptive.

## 13. Métriques d'évaluation

Les métriques sont implémentées dans :

`energicast/metrics.py`

Quatre métriques sont utilisées :

- MAE : erreur absolue moyenne.
- RMSE : racine de l'erreur quadratique moyenne.
- R² : coefficient de détermination.
- MAPE : erreur absolue moyenne en pourcentage.

La MAE est retenue comme métrique principale de sélection, car elle exprime directement l'erreur moyenne en kWh.

Le MAPE exclut les valeurs réelles nulles afin d'éviter une division par zéro.

## 14. Évaluation des baselines

Les baselines sont implémentées dans :

`energicast/baseline.py`

Trois méthodes naïves ont été comparées sur le jeu de validation.

| Baseline | Variable | MAE | RMSE | R² | MAPE (%) |
|---|---|---:|---:|---:|---:|
| Horaire | lag_1 | 9,8502 | 17,1712 | 0,8873 | 2,5099 |
| Hebdomadaire | lag_168 | 21,8133 | 32,9680 | 0,5847 | 5,8257 |
| Journalière | lag_24 | 23,7596 | 39,2571 | 0,4111 | 6,1601 |

La baseline horaire est la meilleure méthode naïve sur le jeu de validation.

Elle constitue la référence principale pour mesurer l'amélioration des modèles Machine Learning à une heure.

## 15. Entraînement des modèles Machine Learning

L'entraînement est implémenté dans :

`energicast/train.py`

Trois modèles ont été entraînés :

- Linear Regression.
- Random Forest Regressor.
- XGBoost Regressor.

### Résultats sur Validation

| Modèle | MAE | RMSE | R² | MAPE (%) |
|---|---:|---:|---:|---:|
| Linear Regression | 8,3197 | 13,0524 | 0,9349 | 2,1836 |
| Random Forest | 5,5728 | 9,8840 | 0,9627 | 1,4786 |
| XGBoost | 5,4099 | 9,2231 | 0,9675 | 1,4401 |

### Temps d'entraînement

| Modèle | Temps |
|---|---:|
| Linear Regression | 0,2764 s |
| Random Forest | 12,2711 s |
| XGBoost | 0,9666 s |

Les trois modèles surpassent la baseline horaire.

XGBoost obtient initialement la meilleure MAE de validation.

## 16. Optimisation des hyperparamètres

L'optimisation est implémentée dans :

`energicast/tune.py`

Une recherche d'hyperparamètres avec validation croisée temporelle a été appliquée aux modèles Random Forest et XGBoost.

| Modèle | MAE initiale | MAE optimisée | Amélioration |
|---|---:|---:|---:|
| Random Forest | 5,5728 | 5,3956 | 3,1791 % |
| XGBoost | 5,4099 | 5,6598 | -4,6186 % |

L'optimisation améliore Random Forest sur le jeu de validation, mais dégrade les performances de XGBoost.

Les modèles initiaux et optimisés ont donc été conservés dans la comparaison finale.

## 17. Sélection du modèle final

Le classement est réalisé selon la MAE de validation.

| Rang | Modèle | MAE Validation |
|---|---|---:|
| 1 | Random Forest optimisé | 5,3956 |
| 2 | XGBoost initial | 5,4099 |
| 3 | Random Forest initial | 5,5728 |
| 4 | XGBoost optimisé | 5,6598 |
| 5 | Linear Regression | 8,3197 |

Le Random Forest optimisé est retenu conformément au critère principal de sélection.

La différence avec XGBoost initial est faible. XGBoost initial présente même un meilleur RMSE et un meilleur R² sur Validation. Le choix de Random Forest repose donc sur la priorité donnée à la MAE, et non sur une supériorité systématique selon toutes les métriques.

### Comparaison graphique

![Comparaison des modèles sur Validation](docs/figures/01_validation_model_comparison.png)

### Hyperparamètres retenus

```python
{
    "n_estimators": 300,
    "max_depth": 20,
    "max_features": 0.7,
    "min_samples_leaf": 4,
    "min_samples_split": 5,
    "bootstrap": True,
    "random_state": 42,
    "n_jobs": 4
}
```

Le modèle final a été réentraîné sur Train et Validation réunis, soit 14 769 observations.

Temps de réentraînement : 14,4181 secondes.

## 18. Évaluation finale sur Test

L'évaluation finale est implémentée dans :

`energicast/evaluate.py`

Le jeu de test contient 2 607 observations.

### Performances finales

| Modèle | MAE | RMSE | R² | MAPE (%) |
|---|---:|---:|---:|---:|
| Random Forest optimisé | 5,4613 | 14,5047 | 0,9729 | 2,1088 |
| Baseline horaire | 10,2957 | 21,5863 | 0,9399 | 3,9016 |
| Baseline journalière | 31,4978 | 57,9087 | 0,5675 | 12,8408 |
| Baseline hebdomadaire | 38,7663 | 67,5492 | 0,4116 | 16,7899 |

Le Random Forest réduit la MAE de 46,9553 % par rapport à la baseline horaire.

Cette évaluation utilise une stratégie rolling one-step : les consommations réelles précédant chaque heure cible sont disponibles.

### Comparaison des consommations réelles et prédites

![Consommations réelles et prédites](docs/figures/02_actual_vs_predicted.png)

### Comparaison des modèles sur Test

![Comparaison sur Test](docs/figures/03_test_model_comparison.png)

## 19. Analyse des erreurs

L'analyse détaillée est disponible dans :

`notebooks/02_model_evaluation.ipynb`

| Indicateur | Valeur |
|---|---:|
| Biais moyen | -0,7702 kWh |
| Erreur absolue moyenne | 5,4613 kWh |
| Erreur absolue médiane | 2,1168 kWh |
| Erreur absolue maximale | 180,6976 kWh |
| Percentile 90 | 10,3923 kWh |
| Percentile 95 | 18,3341 kWh |
| Percentile 99 | 69,8654 kWh |

### Distribution des erreurs

| Seuil | Proportion |
|---|---:|
| Erreur inférieure ou égale à 5 kWh | 73,3026 % |
| Erreur inférieure ou égale à 10 kWh | 89,6433 % |
| Erreur inférieure ou égale à 20 kWh | 95,5504 % |
| Erreur supérieure à 50 kWh | 1,3042 % |

Les vingt plus grandes erreurs représentent 63,5426 % de la somme des erreurs quadratiques.

Cela explique en partie l'écart important entre la MAE et le RMSE.

Le biais négatif, calculé comme consommation réelle moins consommation prédite, indique une légère tendance moyenne à la surestimation.

![Analyse des résidus](docs/figures/04_residual_analysis.png)

## 20. Analyse temporelle des erreurs

| Indicateur | Résultat | MAE |
|---|---|---:|
| Heure la plus difficile | 13h | 9,4621 kWh |
| Heure la plus précise | 1h | 1,7109 kWh |
| Jour le plus difficile | Mercredi | 6,4838 kWh |
| Mois le plus difficile | Septembre | 9,1155 kWh |
| Mois le plus précis | Novembre | 2,7306 kWh |

### Comparaison semaine et week-end

| Période | MAE |
|---|---:|
| Jours ouvrables | 5,9363 kWh |
| Week-end | 4,3240 kWh |

Les variations importantes de consommation constituent une difficulté pour le modèle.

![Analyse temporelle des erreurs](docs/figures/05_temporal_error_analysis.png)

## 21. Interprétabilité du modèle

L'importance des variables a été extraite du Random Forest final.

| Variable | Importance (%) |
|---|---:|
| lag_1 | 68,6983 |
| rolling_mean_3 | 18,5752 |
| lag_2 | 7,4961 |
| hour_cos | 1,3409 |
| lag_3 | 0,7885 |
| lag_168 | 0,7361 |
| rolling_mean_24 | 0,5032 |
| rolling_std_3 | 0,3082 |
| hour_sin | 0,3007 |
| temperature | 0,2955 |

Les trois premières variables représentent environ 94,77 % de l'importance totale.

Le modèle dépend principalement des consommations récentes.

Ces importances sont calculées à partir de la réduction d'impureté des arbres. Elles ne constituent pas une mesure de causalité et peuvent être influencées par les corrélations entre variables.

![Importance des variables](docs/figures/06_feature_importance.png)

## 22. Sauvegarde du modèle

Le modèle final est sérialisé avec Joblib.

Fichier :

`models/best_model.joblib`

Taille : 76 408 273 octets, soit environ 76,4 Mo ou 72,87 Mio.

Les métadonnées et les performances sont sauvegardées dans :

`models/metrics.json`

Le chargement du modèle sérialisé a été vérifié avec succès.

## 23. Développement de la prédiction à une heure

La fonctionnalité est implémentée dans :

`energicast/predict.py`

La fonction principale est :

```python
predict_one_hour(
    history,
    timestamp,
    temperature,
    model=None
)
```

Elle réalise :

1. La validation des entrées.
2. La construction automatique des 23 variables.
3. Le chargement du modèle.
4. La prédiction.
5. La validation du résultat.
6. La construction d'une réponse structurée.

### Test historique réalisé

| Indicateur | Valeur |
|---|---|
| Timestamp | 31/12/2017 23:00 |
| Historique disponible | 168 heures |
| Température | -23,9 °C |
| Consommation réelle | 184,9930 kWh |
| Consommation prédite | 184,9184 kWh |
| Erreur absolue | 0,0746 kWh |

La prédiction obtenue est cohérente avec la prédiction sauvegardée lors de l'évaluation finale.

## 24. Développement de la prévision récursive

La fonctionnalité est implémentée dans :

`energicast/forecast.py`

La fonction principale est :

```python
forecast_recursive(
    history,
    start_timestamp,
    future_temperatures,
    horizon=24,
    model=None
)
```

### Principe

Pour chaque heure future :

1. Construire les variables prédictives.
2. Générer une prédiction.
3. Ajouter cette prédiction à l'historique.
4. Conserver les 168 dernières consommations.
5. Passer à l'heure suivante.

Cette stratégie permet de générer jusqu'à 24 prévisions sans connaître les consommations réelles futures.

### Test du 31 décembre 2017

| Indicateur | Valeur |
|---|---:|
| Horizon | 24 heures |
| Consommation totale réelle | 4 264,6850 kWh |
| Consommation totale prédite | 4 232,8228 kWh |
| MAE | 3,1736 kWh |
| RMSE | 4,2129 kWh |
| R² | -0,1979 |
| MAPE | 1,7675 % |

Le R² négatif sur cette journée indique que le modèle ne reproduit pas suffisamment les variations horaires par rapport à une référence fondée sur la moyenne de cette journée.

Malgré une faible erreur absolue moyenne, cette observation montre l'importance d'utiliser plusieurs métriques et plusieurs fenêtres d'évaluation.

## 25. Évaluation multi-horizon

L'évaluation est implémentée dans :

`energicast/evaluate_forecast.py`

### Protocole

| Paramètre | Valeur |
|---|---:|
| Horizon | 24 heures |
| Historique | 168 heures |
| Pas entre fenêtres | 24 heures |
| Fenêtres évaluées | 108 |
| Prédictions générées | 2 592 |
| Observations exclues | 15 |
| Temps d'évaluation | 117,35 secondes |

Les quinze dernières observations non couvertes par une fenêtre complète ont été exclues de cette évaluation.

Les consommations futures réelles ne sont utilisées que pour calculer les erreurs, et non pour alimenter la récursivité à l'intérieur d'une fenêtre.

### Résultats globaux

| Modèle | MAE | RMSE | R² | MAPE (%) |
|---|---:|---:|---:|---:|
| Random Forest récursif | 17,2109 | 34,2220 | 0,8492 | 7,4299 |
| Baseline journalière | 31,6594 | 58,0748 | 0,5658 | 12,9037 |
| Baseline hebdomadaire | 38,9694 | 67,7435 | 0,4092 | 16,8752 |
| Baseline persistance | 46,8144 | 61,6403 | 0,5109 | 19,3784 |

Le modèle réduit la MAE globale de 63,2359 % par rapport à la baseline de persistance.

![Comparaison globale multi-horizon](docs/figures/07_forecast_global_comparison.png)

### Performances par horizon

| Horizon | MAE | RMSE | R² | MAPE (%) |
|---|---:|---:|---:|---:|
| H+1 | 5,3846 | 8,7112 | 0,9883 | 1,8744 |
| H+3 | 12,8180 | 25,1096 | 0,9205 | 4,4021 |
| H+6 | 20,4451 | 37,9057 | 0,8416 | 7,1442 |
| H+12 | 17,5756 | 36,0718 | 0,7871 | 8,6291 |
| H+18 | 14,8343 | 33,4659 | 0,8015 | 6,8845 |
| H+24 | 31,5423 | 43,8239 | 0,6153 | 13,2152 |

L'erreur augmente globalement avec l'horizon, sans progression strictement monotone.

Les résultats H+1 de cette évaluation sont calculés sur 108 origines de prévision, contrairement à l'évaluation horaire principale qui porte sur 2 607 observations.

![Performances par horizon](docs/figures/08_forecast_horizon_performance.png)

### Exemples de fenêtres

Trois fenêtres représentatives ont été identifiées :

- Meilleure fenêtre : numéro 87.
- Fenêtre médiane : numéro 108.
- Fenêtre la plus difficile : numéro 14.

![Exemples de fenêtres](docs/figures/09_forecast_window_examples.png)

### Évaluation des consommations totales sur 24 heures

| Métrique | Valeur |
|---|---:|
| MAE | 312,8964 kWh |
| RMSE | 556,5651 kWh |
| R² | 0,8994 |
| MAPE | 5,2718 % |

![Consommations totales sur 24 heures](docs/figures/10_forecast_daily_totals.png)

## 26. Tests unitaires

Les tests sont disponibles dans le dossier tests.

| Fichier | Fonctionnalité testée |
|---|---|
| test_features.py | Construction des variables |
| test_split.py | Découpage chronologique |
| test_metrics.py | Calcul des métriques |
| test_predict.py | Prédiction horaire |
| test_forecast.py | Prévision récursive |

Les tests vérifient notamment :

- Les dimensions des données.
- L'ordre des variables.
- Les valeurs manquantes.
- La cohérence des retards temporels.
- Les statistiques glissantes.
- L'exclusion de la cible dans les variables historiques testées.
- L'absence de chevauchement entre les ensembles.
- L'exactitude des métriques.
- La validation des entrées.
- La gestion des horizons invalides.
- La récursivité des prédictions.
- La cohérence entre prédiction horaire et prévision H+1.
- La non-modification de l'historique original.

Commande exécutée :

```powershell
python -m pytest tests/ -v
```

Résultat réel :

```text
======================= 89 passed in 4.67s =======================
```

Les 89 tests unitaires ont réussi.

Ces tests concernent les modules Data & Machine Learning. Ils ne constituent pas des tests d'intégration FastAPI ou Streamlit.

## 27. Structure de la contribution

```text
groupe 7/
|
|-- data/
|   |-- raw/
|   |-- processed/
|
|-- docs/
|   |-- adr/
|   |-- figures/
|   |-- etude-de-conception.md
|   |-- ML_INTEGRATION.md
|   |-- API_CONTRACT.md
|
|-- energicast/
|   |-- __init__.py
|   |-- config.py
|   |-- data.py
|   |-- features.py
|   |-- split.py
|   |-- metrics.py
|   |-- baseline.py
|   |-- train.py
|   |-- tune.py
|   |-- evaluate.py
|   |-- predict.py
|   |-- forecast.py
|   |-- evaluate_forecast.py
|
|-- models/
|   |-- best_model.joblib
|   |-- metrics.json
|   |-- forecast_summary.json
|   |-- fichiers de resultats CSV et JSON
|
|-- notebooks/
|   |-- 01_eda.ipynb
|   |-- 02_model_evaluation.ipynb
|
|-- tests/
|   |-- test_features.py
|   |-- test_split.py
|   |-- test_metrics.py
|   |-- test_predict.py
|   |-- test_forecast.py
|
|-- README_DOUAE.md
```

## 28. Principaux livrables

### Données préparées

- energicast_clean.csv
- energicast_features.csv
- train.csv
- validation.csv
- test.csv
- eda_summary.json
- split_summary.json

### Modèle et résultats

- best_model.joblib
- metrics.json
- baseline_results.csv
- training_results.csv
- tuning_results.csv
- candidate_ranking.csv
- test_predictions.csv
- test_baseline_results.csv
- feature_importance.csv
- error_summary.csv
- largest_test_errors.csv
- hourly_errors.csv
- weekly_errors.csv
- monthly_errors.csv
- weekend_errors.csv
- forecast_predictions.csv
- forecast_horizon_metrics.csv
- forecast_global_metrics.csv
- forecast_daily_totals.csv
- forecast_summary.json

### Notebooks

- 01_eda.ipynb
- 02_model_evaluation.ipynb

### Documentation

- ML_INTEGRATION.md
- API_CONTRACT.md
- README_DOUAE.md

### Visualisations

Dix graphiques d'évaluation sont disponibles dans docs/figures.

## 29. Reproduction du pipeline

Les commandes suivantes doivent être exécutées depuis le dossier du projet, dans un environnement Python compatible.

### Installation des dépendances

```powershell
uv pip install pandas numpy scikit-learn xgboost joblib matplotlib seaborn plotly pytest requests
```

### Préparation initiale

Les fichiers sources BDG2 doivent être disponibles dans data/raw.

Exécuter le notebook 01_eda.ipynb afin de reproduire l'analyse exploratoire et la génération du dataset nettoyé.

### Vérification des données

```powershell
python -m energicast.data
```

### Feature Engineering

```powershell
python -m energicast.features
```

### Découpage chronologique

```powershell
python -m energicast.split
```

### Vérification des métriques

```powershell
python -m energicast.metrics
```

### Évaluation des baselines

```powershell
python -m energicast.baseline
```

### Entraînement

```powershell
python -m energicast.train
```

### Optimisation

```powershell
python -m energicast.tune
```

### Évaluation finale

```powershell
python -m energicast.evaluate
```

### Prédiction horaire

```powershell
python -m energicast.predict
```

### Prévision récursive

```powershell
python -m energicast.forecast
```

### Évaluation multi-horizon

```powershell
python -m energicast.evaluate_forecast
```

### Visualisations et analyse des erreurs

Exécuter le notebook 02_model_evaluation.ipynb après la génération des résultats d'évaluation.

### Tests unitaires

```powershell
python -m pytest tests/ -v
```

## 30. Intégration avec les autres composants

Deux documents techniques ont été préparés pour faciliter la collaboration.

### Guide Machine Learning

[Consulter ML_INTEGRATION.md](docs/ML_INTEGRATION.md)

Ce document explique le chargement du modèle, les fonctions disponibles, les contraintes des données et les performances obtenues.

### Contrat API

[Consulter API_CONTRACT.md](docs/API_CONTRACT.md)

Ce document propose les structures de requêtes et de réponses pour les endpoints suivants :

- GET /health
- POST /v1/predict
- POST /v1/forecast
- GET /v1/metrics

Le Backend et le Frontend seront intégrés par les membres responsables de ces composants.

## 31. Limites du travail réalisé

Malgré les performances obtenues, plusieurs limites doivent être prises en considération.

### Généralisation

Le modèle est entraîné et évalué sur un seul bâtiment.

Sa capacité à généraliser à d'autres bâtiments n'a pas été démontrée.

### Ancienneté des données

Les données utilisées couvrent uniquement les années 2016 et 2017.

Une évolution des habitudes de consommation pourrait affecter les performances futures.

### Dépendance aux consommations récentes

Le modèle dépend fortement des variables retardées.

Les changements soudains de consommation sont donc difficiles à anticiper.

### Accumulation des erreurs

La prévision récursive réutilise les prédictions précédentes.

Les erreurs peuvent ainsi se propager au cours de l'horizon.

### Températures futures

L'évaluation historique utilise des températures réellement observées.

En production, les températures devront provenir d'une source de prévisions météorologiques.

Les performances obtenues ne prennent donc pas en compte les erreurs de prévision météorologique.

### Continuité temporelle

Les fonctions de prédiction reçoivent un historique numérique sans timestamps individuels.

La continuité des 168 heures doit être garantie par le Backend ou par la source des données.

### Incertitude

Le modèle fournit des prédictions ponctuelles.

Aucun intervalle de confiance ou de prédiction n'est actuellement disponible.

## 32. Perspectives d'amélioration

Plusieurs évolutions peuvent être envisagées :

- Intégration de prévisions météorologiques réelles.
- Ajout de données plus récentes.
- Entraînement sur plusieurs bâtiments.
- Ajout de variables liées à l'occupation des bâtiments.
- Prise en compte des jours fériés.
- Comparaison avec des modèles directs multi-horizons.
- Développement d'intervalles de prédiction.
- Surveillance des performances en production.
- Détection de dérive des données.
- Automatisation du réentraînement.

Ces éléments constituent des perspectives et ne sont pas présentés comme des fonctionnalités déjà réalisées.

## 33. Bilan de ma contribution

| Fonctionnalité | Statut |
|---|---|
| Analyse des données brutes | Terminée |
| Sélection du bâtiment | Terminée |
| Nettoyage et fusion | Terminés |
| Analyse exploratoire | Terminée |
| Feature Engineering | Terminé |
| Découpage chronologique | Terminé |
| Évaluation des baselines | Terminée |
| Entraînement des modèles | Terminé |
| Optimisation des hyperparamètres | Terminée |
| Sélection du modèle final | Terminée |
| Évaluation finale | Terminée |
| Analyse des erreurs | Terminée |
| Interprétabilité | Terminée |
| Sérialisation du modèle | Terminée |
| Prédiction H+1 | Terminée |
| Prévision récursive H+24 | Terminée |
| Évaluation multi-horizon | Terminée |
| Visualisations | Terminées |
| Tests unitaires | 89 réussis |
| Documentation technique | Terminée |
| Intégration Backend et Frontend | À réaliser collectivement |

## 34. Conclusion

Ma contribution au projet EnergiCast a permis de développer un pipeline complet de prédiction de la consommation électrique horaire, depuis la préparation des données jusqu'à la mise à disposition d'un modèle Machine Learning exploitable.

Après comparaison de plusieurs modèles et optimisation des hyperparamètres, le Random Forest optimisé a été sélectionné.

Sur le jeu de test, il obtient une MAE de 5,4613 kWh, un R² de 0,9729 et un MAPE de 2,1088 % pour la prédiction à une heure.

La prévision récursive jusqu'à 24 heures obtient une MAE globale de 17,2109 kWh et un MAPE de 7,4299 %, avec une réduction de la MAE de 63,2359 % par rapport à la baseline de persistance.

Les 89 tests unitaires réussis confirment le bon fonctionnement des fonctionnalités testées.

Le modèle final, les résultats d'évaluation, les visualisations et les documents d'intégration sont disponibles pour permettre la poursuite du développement de l'application EnergiCast.

---

**Douae Kouchih**

**Groupe 7 — Data & Machine Learning**

**EnergiCast — EMSI — 2026/2027**