# EnergiCast — Guide d'intégration Machine Learning

## 1. Informations générales

- Projet : EnergiCast
- Groupe : 7
- Responsable Data & Machine Learning : Douae Kouchih
- Responsable Backend et déploiement : Sofia Hazime
- Responsable Streamlit et assistant intelligent : Sara Hasnaoui

## 2. Objectif

Le module Machine Learning permet de prédire la consommation électrique horaire d'un bâtiment à partir de son historique de consommation, des informations calendaires et de la température extérieure.

Deux fonctionnalités sont disponibles :

- Prédiction de la consommation à une heure.
- Prévision récursive de la consommation de 1 à 24 heures.

## 3. Bâtiment étudié

| Propriété | Valeur |
|---|---|
| Identifiant | Hog_office_Bill |
| Site | Hog |
| Type | Office |
| Surface | 13 375,5 m² |
| Fréquence | Horaire |
| Unité de consommation | kWh |
| Unité de température | °C |
| Historique minimal | 168 heures |
| Horizon maximal | 24 heures |

Le modèle est spécifique au bâtiment sélectionné. Il n'a pas été validé sur d'autres bâtiments.

## 4. Modèle final

Le modèle sélectionné est un Random Forest Regressor optimisé.

Paramètres principaux :

| Paramètre | Valeur |
|---|---|
| n_estimators | 300 |
| max_depth | 20 |
| max_features | 0.7 |
| min_samples_leaf | 4 |
| min_samples_split | 5 |
| random_state | 42 |
| n_jobs | 4 |

Le modèle est sauvegardé dans :

`models/best_model.joblib`

Sa taille est de 76 408 273 octets.

Il est accompagné du fichier :

`models/metrics.json`

Le modèle peut être chargé directement sans réentraînement.

## 5. Structure des modules Python

| Fichier | Responsabilité |
|---|---|
| config.py | Configuration centralisée |
| data.py | Chargement et validation des données |
| features.py | Construction des variables prédictives |
| split.py | Découpage chronologique |
| metrics.py | Calcul des métriques |
| baseline.py | Évaluation des modèles naïfs |
| train.py | Entraînement des modèles |
| tune.py | Optimisation des hyperparamètres |
| evaluate.py | Évaluation finale |
| predict.py | Prédiction à une heure |
| forecast.py | Prévision récursive |
| evaluate_forecast.py | Évaluation multi-horizon |
| __init__.py | Initialisation du package |

## 6. Installation

Depuis la racine du projet, installer les dépendances nécessaires dans l'environnement Python du projet.

```powershell
uv pip install pandas numpy scikit-learn joblib xgboost
```

L'environnement utilisé pour l'entraînement comprend notamment :

- pandas 3.1.2
- numpy 2.4.6
- scikit-learn 1.9.1
- xgboost 3.2.0

Il est recommandé de conserver les mêmes versions pour garantir la compatibilité du modèle sérialisé.

## 7. Chargement du modèle

```python
from energicast.predict import load_model

model = load_model()
```

La fonction vérifie :

- L'existence du fichier Joblib.
- La présence de la méthode predict.
- La compatibilité du nombre de variables.
- L'ordre des variables lorsque cette information est disponible.

Le modèle est conservé en mémoire grâce à un cache LRU afin d'éviter les chargements répétés.

Seul un fichier Joblib provenant d'une source de confiance doit être chargé.

## 8. Prédiction à une heure

### Fonction disponible

```python
from energicast.predict import predict_one_hour
```

Signature :

```python
predict_one_hour(
    history,
    timestamp,
    temperature,
    model=None
)
```

### Paramètres

- history : historique d'au moins 168 consommations horaires.
- timestamp : date et heure cible.
- temperature : température extérieure de l'heure cible.
- model : modèle déjà chargé, facultatif.

L'historique doit être ordonné de la consommation la plus ancienne à la plus récente.

La dernière consommation de l'historique doit correspondre à l'heure précédant immédiatement l'heure cible.

### Exemple d'utilisation

```python
from energicast.predict import predict_one_hour

history = [180.0] * 168

result = predict_one_hour(
    history=history,
    timestamp="2017-12-31T23:00:00",
    temperature=-23.9
)

print(result)
```

Cet historique constant est uniquement un exemple technique. Pour une prédiction réelle, il doit être remplacé par les consommations effectivement observées.

### Exemple de réponse réellement obtenue pendant les tests

```json
{
    "building_id": "Hog_office_Bill",
    "timestamp": "2017-12-31T23:00:00",
    "prediction_kwh": 184.9184255848134,
    "horizon_hours": 1,
    "model": "random_forest_tuned"
}
```

Pour ce test historique, la consommation réelle était de 184,993 kWh et l'erreur absolue de 0,0746 kWh.

## 9. Prévision récursive de 1 à 24 heures

### Fonction disponible

```python
from energicast.forecast import forecast_recursive
```

Signature :

```python
forecast_recursive(
    history,
    start_timestamp,
    future_temperatures,
    horizon=24,
    model=None
)
```

### Paramètres

- history : au moins 168 consommations horaires historiques.
- start_timestamp : première heure à prédire.
- future_temperatures : températures correspondant aux heures futures.
- horizon : entier compris entre 1 et 24.
- model : modèle déjà chargé, facultatif.

Le nombre de températures doit correspondre exactement à l'horizon demandé.

### Exemple d'utilisation

```python
from energicast.forecast import forecast_recursive

history = [180.0] * 168

future_temperatures = [-22.0] * 24

result = forecast_recursive(
    history=history,
    start_timestamp="2017-12-31T00:00:00",
    future_temperatures=future_temperatures,
    horizon=24
)

print(result)
```

Les valeurs utilisées ici sont fictives et servent uniquement à illustrer l'appel de la fonction.

### Structure de la réponse

La réponse contient les champs suivants :

| Champ | Description |
|---|---|
| building_id | Identifiant du bâtiment |
| model | Nom du modèle |
| strategy | Stratégie recursive |
| start_timestamp | Première heure prédite |
| end_timestamp | Dernière heure prédite |
| horizon_hours | Nombre d'heures prédites |
| total_prediction_kwh | Consommation totale prédite |
| average_prediction_kwh | Consommation moyenne |
| min_prediction_kwh | Consommation minimale |
| max_prediction_kwh | Consommation maximale |
| forecasts | Liste des prévisions horaires |

Chaque élément de forecasts contient :

- timestamp
- horizon_hours
- temperature
- prediction_kwh

### Principe de la récursivité

La première prédiction utilise les consommations historiques observées.

Pour chaque heure suivante, la consommation précédemment prédite est ajoutée à l'historique.

Les 168 dernières valeurs sont conservées à chaque itération.

Aucune consommation réelle future n'est nécessaire pour générer la prévision.

## 10. Variables prédictives

Les 23 variables sont générées automatiquement par le module predict.py.

### Température

- temperature

### Variables calendaires

- hour
- day_of_week
- month
- is_weekend

### Encodages cycliques

- hour_sin
- hour_cos
- day_sin
- day_cos
- month_sin
- month_cos

### Consommations retardées

- lag_1
- lag_2
- lag_3
- lag_24
- lag_48
- lag_168

### Statistiques glissantes

- rolling_mean_3
- rolling_mean_24
- rolling_mean_168
- rolling_std_3
- rolling_std_24
- rolling_std_168

Le Backend et Streamlit ne doivent pas recalculer manuellement ces variables. Leur construction est déjà intégrée au module de prédiction.

## 11. Contraintes de validation

Les fonctions Machine Learning vérifient :

- Un historique unidimensionnel.
- Un minimum de 168 consommations.
- Des consommations non négatives.
- L'absence de valeurs NaN et infinies.
- Un timestamp valide correspondant à une heure exacte.
- Un timestamp sans fuseau horaire explicite, conformément à la convention du dataset.
- Des températures finies.
- Un horizon entier compris entre 1 et 24.
- La correspondance entre le nombre de températures et l'horizon.
- La validité des prédictions obtenues.

La continuité temporelle de l'historique doit être garantie par le Backend, car les fonctions reçoivent les consommations sous forme de valeurs numériques sans timestamps individuels.

## 12. Performances du modèle

### Prédiction horaire H+1

Évaluation sur 2 607 observations de test.

| Métrique | Random Forest | Baseline naïve horaire |
|---|---:|---:|
| MAE | 5,4613 | 10,2957 |
| RMSE | 14,5047 | 21,5863 |
| R² | 0,9729 | 0,9399 |
| MAPE (%) | 2,1088 | 3,9016 |

Réduction de la MAE : 46,96 %.

### Prévision récursive

Évaluation sur 108 fenêtres non chevauchantes de 24 heures, soit 2 592 prédictions.

| Métrique | Valeur |
|---|---:|
| MAE | 17,2109 kWh |
| RMSE | 34,2220 kWh |
| R² | 0,8492 |
| MAPE | 7,4299 % |

Réduction de la MAE par rapport à la baseline de persistance : 63,24 %.

### Consommation totale sur 24 heures

| Métrique | Valeur |
|---|---:|
| MAE | 312,8964 kWh |
| RMSE | 556,5651 kWh |
| R² | 0,8994 |
| MAPE | 5,2718 % |

## 13. Intégration Backend — Sofia

Le Backend FastAPI devra :

1. Charger le modèle final.
2. Valider les requêtes entrantes.
3. Vérifier la continuité et l'ordre chronologique des données historiques.
4. Appeler predict_one_hour pour la prédiction horaire.
5. Appeler forecast_recursive pour les prévisions multi-horizons.
6. Retourner les résultats au format JSON.
7. Gérer les erreurs de validation et les erreurs internes.
8. Exposer les métriques du modèle.

Endpoints prévus :

- GET /health
- POST /v1/predict
- POST /v1/forecast
- GET /v1/metrics

Ces endpoints constituent le périmètre d'intégration prévu et ne sont pas implémentés dans la contribution Data & ML.

## 14. Intégration Streamlit — Sara

L'interface devra communiquer avec le Backend FastAPI.

Éléments recommandés :

- Sélection de la date et de l'heure cible.
- Sélection de l'horizon de prévision.
- Affichage de la consommation prédite.
- Courbe des prévisions horaires.
- Consommation totale sur l'horizon.
- Indicateurs minimum, maximum et moyenne.
- Affichage des performances du modèle.
- Gestion des erreurs et des données indisponibles.

L'assistant intelligent pourra exploiter les résultats retournés par l'API pour expliquer les prévisions et les performances du modèle.

## 15. Fichiers utiles pour l'intégration

### Fichiers indispensables

- models/best_model.joblib
- models/metrics.json
- energicast/config.py
- energicast/predict.py
- energicast/forecast.py
- energicast/metrics.py
- energicast/__init__.py

### Données utiles pour la démonstration

- data/processed/energicast_clean.csv

### Résultats complémentaires

- models/forecast_summary.json
- models/forecast_global_metrics.csv
- models/forecast_horizon_metrics.csv
- models/forecast_predictions.csv
- models/forecast_daily_totals.csv
- models/feature_importance.csv
- models/test_predictions.csv

Les visualisations sont disponibles dans docs/figures.

## 16. Commandes de vérification

Depuis la racine du projet :

```powershell
python -m energicast.predict
```

```powershell
python -m energicast.forecast
```

```powershell
python -m pytest tests/ -v
```

Résultat obtenu le 6 décembre 2026 :

89 passed in 4.67s

## 17. Limites et précautions

- Le modèle est entraîné sur un seul bâtiment.
- Les données historiques couvrent les années 2016 et 2017.
- Un historique d'au moins sept jours est indispensable.
- Les prévisions récursives peuvent accumuler des erreurs.
- Les variations brusques de consommation sont plus difficiles à anticiper.
- L'évaluation historique utilise les températures réellement observées, et non des prévisions météorologiques.
- Les performances en production devront être évaluées avec les températures prévisionnelles réellement disponibles.
- Le modèle doit être chargé avec des versions compatibles des bibliothèques Python.
- Les résultats obtenus sur le jeu de test ne constituent pas une garantie de performance future.

## 18. Statut de la contribution Data & ML

Les fonctionnalités de préparation des données, d'entraînement, d'évaluation, de prédiction horaire et de prévision récursive sont implémentées et testées.

Le modèle final est disponible pour l'intégration Backend et Streamlit.

L'intégration complète de l'application reste à réaliser par les membres responsables des autres composants.