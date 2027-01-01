# Contrat actif 1.0.0

Base Docker http://127.0.0.1:8000, Swagger /docs, OpenAPI /openapi.json. JSON, heures locales ISO sans fuseau. Codes 200, 401, 409 pour les doublons, 422 pour les erreurs de validation, 503 en cas d'indisponibilité. Toutes les routes de données exigent X-API-Key. Utiliser la clé administrateur uniquement pour les observations.

| Route | Contenu |
|---|---|
| GET /health | Contrôle public du modèle |
| POST /v1/predict ou /predict | history de 168 valeurs en kWh, timestamp, temperature, building_id facultatif |
| POST /v1/forecast | history, start_timestamp, horizon de 1 à 24, future_temperatures de même longueur |
| GET /v1/metrics ou /metrics | Rapport historique initial |
| GET /v1/model/info ou /model/info | Version active, empreinte, variables et run si disponible |
| POST /v1/explain | Contrat de predict, référence et contributions en kWh |
| GET /v1/history | end et hours pour les mesures |
| GET /v1/evaluation | Mesures et sorties du test initial |
| GET /v1/monitoring | Erreurs, p50/p95 en ms, alertes et scores |
| POST /v1/observations | Lot administrateur, voir operations.md |

Exemple avec le client HTTPX et les variables de .env depuis la racine du projet

```python
from dotenv import load_dotenv
from energicast.client import Client
load_dotenv(".env")
api = Client()
history = [r["electricity_kwh"] for r in api.call("history")]
print(api.call("predict", dict(history=history, timestamp="2018-01-01T00:00:00", temperature=5)))
```

Les exemples suivants conservent le format initial. La table ci-dessus et le contrat OpenAPI actif priment.

# EnergiCast — Contrat API

## 1. Informations générales

- Projet : EnergiCast
- Groupe : 7
- Responsable Data & ML : Douae Kouchih
- Responsable Backend : Sofia Hazime
- Responsable Frontend et assistant intelligent : Sara Hasnaoui
- Version proposée de l'API : v1
- Format des échanges : JSON

Ce document définit le contrat d'intégration proposé entre les modules Machine Learning, le Backend FastAPI et l'interface Streamlit.

Les endpoints décrits devront être implémentés et validés par la responsable Backend.

## 2. Architecture des échanges

```text
Streamlit / Assistant intelligent
              |
              | Requetes HTTP / JSON
              v
         Backend FastAPI
              |
              v
     Validation des donnees
              |
              v
       Modules Machine Learning
       predict.py / forecast.py
              |
              v
       best_model.joblib
              |
              v
         Reponse JSON
```

Le Backend constitue l'intermédiaire entre le Frontend et le modèle Machine Learning.

## 3. Conventions générales

- Identifiant du bâtiment : Hog_office_Bill
- Unité de consommation : kWh
- Unité de température : °C
- Fréquence des observations : une heure
- Historique minimal : 168 heures
- Horizon maximal : 24 heures
- Format des dates : ISO 8601
- Convention temporelle : timestamps sans fuseau horaire explicite, conformément au dataset utilisé.

Adresse locale proposée :

```text
http://localhost:8000
```

## 4. Liste des endpoints

| Méthode | Endpoint | Fonction |
|---|---|---|
| GET | /health | Vérification de l'état du service |
| POST | /v1/predict | Prédiction à une heure |
| POST | /v1/forecast | Prévision de 1 à 24 heures |
| GET | /v1/metrics | Consultation des performances |

## 5. Endpoint GET /health

### Objectif

Vérifier que le service Backend est disponible et que le modèle Machine Learning peut être chargé.

### Requête

```http
GET /health
```

### Réponse proposée

Code HTTP : 200 OK

```json
{
    "status": "healthy",
    "model_loaded": true,
    "model": "random_forest_tuned",
    "building_id": "Hog_office_Bill"
}
```

Si le modèle est indisponible, le Backend pourra retourner un code HTTP 503.

## 6. Endpoint POST /v1/predict

### Objectif

Prédire la consommation électrique d'une heure cible.

### Corps de la requête

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| building_id | string | Oui | Identifiant du bâtiment |
| timestamp | string | Oui | Heure cible |
| temperature | float | Oui | Température extérieure cible |
| history | array de float | Oui | Au moins 168 consommations horaires |

### Contraintes

- building_id doit correspondre à Hog_office_Bill.
- history doit contenir au moins 168 valeurs.
- Les consommations doivent être positives ou nulles.
- Les valeurs doivent être finies.
- L'historique doit être classé de la plus ancienne à la plus récente.
- La dernière consommation doit correspondre à l'heure précédant la date cible.
- Le timestamp doit correspondre à une heure exacte.

### Exemple de construction d'une requête valide

```python
import requests

payload = {
    "building_id": "Hog_office_Bill",
    "timestamp": "2017-12-31T23:00:00",
    "temperature": -23.9,
    "history": [180.0] * 168
}

response = requests.post(
    "http://localhost:8000/v1/predict",
    json=payload,
    timeout=30
)

print(response.status_code)
print(response.json())
```

Les consommations constantes utilisées dans cet exemple sont fictives.

### Appel du module Machine Learning

```python
from energicast.predict import predict_one_hour

result = predict_one_hour(
    history=payload["history"],
    timestamp=payload["timestamp"],
    temperature=payload["temperature"]
)
```

Le Backend doit vérifier building_id avant cet appel.

### Exemple de réponse

Code HTTP : 200 OK

```json
{
    "building_id": "Hog_office_Bill",
    "timestamp": "2017-12-31T23:00:00",
    "prediction_kwh": 184.9184255848134,
    "horizon_hours": 1,
    "model": "random_forest_tuned"
}
```

Cette réponse correspond à un test historique réellement effectué avec les consommations observées. Elle ne correspond pas nécessairement à la requête fictive présentée précédemment.

## 7. Endpoint POST /v1/forecast

### Objectif

Générer une prévision récursive de consommation électrique sur un horizon compris entre 1 et 24 heures.

### Corps de la requête

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| building_id | string | Oui | Identifiant du bâtiment |
| start_timestamp | string | Oui | Première heure cible |
| history | array de float | Oui | Historique des consommations |
| future_temperatures | array de float | Oui | Températures futures |
| horizon | integer | Oui | Nombre d'heures à prédire |

### Contraintes

- horizon doit être un entier compris entre 1 et 24.
- history doit contenir au moins 168 consommations horaires.
- Le nombre de températures doit être égal à horizon.
- Les températures doivent être finies.
- Les consommations historiques doivent être non négatives.
- start_timestamp doit correspondre à une heure exacte.
- L'historique doit précéder immédiatement la première heure cible.

### Exemple de requête

```python
import requests

payload = {
    "building_id": "Hog_office_Bill",
    "start_timestamp": "2017-12-31T00:00:00",
    "history": [180.0] * 168,
    "future_temperatures": [-22.0] * 24,
    "horizon": 24
}

response = requests.post(
    "http://localhost:8000/v1/forecast",
    json=payload,
    timeout=60
)

print(response.status_code)
print(response.json())
```

Les données de cet exemple sont fictives.

### Appel du module Machine Learning

```python
from energicast.forecast import forecast_recursive

result = forecast_recursive(
    history=payload["history"],
    start_timestamp=payload["start_timestamp"],
    future_temperatures=payload["future_temperatures"],
    horizon=payload["horizon"]
)
```

### Structure de la réponse

| Champ | Type |
|---|---|
| building_id | string |
| model | string |
| strategy | string |
| start_timestamp | string |
| end_timestamp | string |
| horizon_hours | integer |
| total_prediction_kwh | float |
| average_prediction_kwh | float |
| min_prediction_kwh | float |
| max_prediction_kwh | float |
| forecasts | array d'objets |

Chaque objet de forecasts contient :

| Champ | Type |
|---|---|
| timestamp | string |
| horizon_hours | integer |
| temperature | float |
| prediction_kwh | float |

### Exemple de réponse pour un horizon de deux heures

```json
{
    "building_id": "Hog_office_Bill",
    "model": "random_forest_tuned",
    "strategy": "recursive",
    "start_timestamp": "2017-12-31T00:00:00",
    "end_timestamp": "2017-12-31T01:00:00",
    "horizon_hours": 2,
    "total_prediction_kwh": 348.7611,
    "average_prediction_kwh": 174.38055,
    "min_prediction_kwh": 174.1586,
    "max_prediction_kwh": 174.6025,
    "forecasts": [
        {
            "timestamp": "2017-12-31T00:00:00",
            "horizon_hours": 1,
            "temperature": -21.7,
            "prediction_kwh": 174.6025
        },
        {
            "timestamp": "2017-12-31T01:00:00",
            "horizon_hours": 2,
            "temperature": -21.7,
            "prediction_kwh": 174.1586
        }
    ]
}
```

Cet exemple est construit à partir des deux premières prédictions arrondies du test historique du 31 décembre 2017.

### Règles de cohérence

- La longueur de forecasts doit être égale à horizon_hours.
- Les timestamps doivent être espacés d'une heure.
- total_prediction_kwh doit correspondre à la somme des prédictions.
- average_prediction_kwh doit correspondre à leur moyenne.
- Les prédictions doivent être finies et non négatives.

## 8. Endpoint GET /v1/metrics

### Objectif

Permettre au Frontend et à l'assistant intelligent de consulter les performances du modèle.

### Sources

```text
models/metrics.json
models/forecast_summary.json
```

### Réponse proposée

```json
{
    "building_id": "Hog_office_Bill",
    "model": "random_forest_tuned",
    "number_of_features": 23,
    "one_hour": {
        "observations": 2607,
        "mae": 5.4613,
        "rmse": 14.5047,
        "r2": 0.9729,
        "mape": 2.1088,
        "baseline_mae": 10.2957,
        "improvement_pct": 46.9553
    },
    "recursive_forecast": {
        "horizon_hours": 24,
        "windows": 108,
        "observations": 2592,
        "mae": 17.2109,
        "rmse": 34.2220,
        "r2": 0.8492,
        "mape": 7.4299,
        "persistence_baseline_mae": 46.8144,
        "improvement_pct": 63.2359
    },
    "daily_total": {
        "mae": 312.8964,
        "rmse": 556.5651,
        "r2": 0.8994,
        "mape": 5.2718
    },
    "temperature_source": "observed_historical"
}
```

Les valeurs correspondent aux résultats effectivement obtenus pendant l'évaluation.

Le Backend doit lire les fichiers JSON sauvegardés plutôt que coder manuellement les valeurs des métriques.

## 9. Gestion des erreurs

| Code HTTP | Signification | Exemple |
|---|---|---|
| 200 | Succès | Prédiction générée |
| 404 | Ressource introuvable | Bâtiment non pris en charge |
| 422 | Données invalides | Historique insuffisant |
| 500 | Erreur interne | Erreur inattendue pendant la prédiction |
| 503 | Service indisponible | Modèle non chargé |

### Exemple d'erreur de validation

```json
{
    "detail": "Au moins 168 consommations historiques sont necessaires."
}
```

### Exemple d'horizon invalide

```json
{
    "detail": "L'horizon doit etre compris entre 1 et 24 heures."
}
```

FastAPI peut également retourner sa structure standard de validation Pydantic avec une liste d'erreurs dans detail.

Le Frontend doit pouvoir gérer ces deux formats.

## 10. Schémas Pydantic recommandés

Les schémas suivants sont proposés comme point de départ pour Sofia. Ils ne constituent pas une implémentation Backend déjà testée.

```python
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    field_validator,
    model_validator,
)


Consumption = Annotated[
    FiniteFloat,
    Field(ge=0)
]


class BasePredictionRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    building_id: Literal["Hog_office_Bill"]

    history: list[Consumption] = Field(
        min_length=168
    )


class PredictRequest(BasePredictionRequest):

    timestamp: datetime
    temperature: FiniteFloat

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value):

        if value.tzinfo is not None:
            raise ValueError(
                "Le timestamp doit etre sans fuseau horaire."
            )

        if value.minute or value.second or value.microsecond:
            raise ValueError(
                "Le timestamp doit correspondre a une heure exacte."
            )

        return value


class ForecastRequest(BasePredictionRequest):

    start_timestamp: datetime

    future_temperatures: list[FiniteFloat]

    horizon: int = Field(
        default=24,
        ge=1,
        le=24,
        strict=True
    )

    @field_validator("start_timestamp")
    @classmethod
    def validate_start_timestamp(cls, value):

        if value.tzinfo is not None:
            raise ValueError(
                "Le timestamp doit etre sans fuseau horaire."
            )

        if value.minute or value.second or value.microsecond:
            raise ValueError(
                "Le timestamp doit correspondre a une heure exacte."
            )

        return value

    @model_validator(mode="after")
    def validate_temperatures(self):

        if len(self.future_temperatures) != self.horizon:
            raise ValueError(
                "Le nombre de temperatures doit correspondre a l'horizon."
            )

        return self
```

Ces schémas nécessitent Pydantic v2.

Avec le champ building_id défini comme Literal, un bâtiment invalide déclenchera une erreur de validation 422. Si Sofia souhaite retourner un code 404, elle devra effectuer cette vérification séparément.

## 11. Scénarios de tests API recommandés

| ID | Scénario | Résultat attendu |
|---|---|---|
| API-01 | Service disponible | HTTP 200 |
| API-02 | Prédiction avec 168 valeurs | HTTP 200 |
| API-03 | Historique de 167 valeurs | HTTP 422 |
| API-04 | Consommation négative | HTTP 422 |
| API-05 | Timestamp non horaire | HTTP 422 |
| API-06 | Température invalide | HTTP 422 |
| API-07 | Prévision sur une heure | HTTP 200 |
| API-08 | Prévision sur 24 heures | HTTP 200 |
| API-09 | Horizon de 25 heures | HTTP 422 |
| API-10 | Horizon de zéro heure | HTTP 422 |
| API-11 | Nombre de températures incorrect | HTTP 422 |
| API-12 | Bâtiment non pris en charge | HTTP 404 ou 422 selon le contrat retenu |
| API-13 | Consultation des métriques | HTTP 200 |
| API-14 | Modèle indisponible | HTTP 503 |
| API-15 | Cohérence des totaux prévisionnels | Valeurs cohérentes |
| API-16 | Cohérence entre predict et forecast H+1 | Prédictions identiques à tolérance numérique près |

Ces tests sont à réaliser après l'implémentation du Backend.

Les 89 tests déjà réussis concernent les modules Data & Machine Learning et non les endpoints FastAPI.

## 12. Recommandations de déploiement

- Charger le modèle au démarrage du service.
- Réutiliser le modèle conservé en mémoire.
- Ne pas réentraîner le modèle à chaque requête.
- Conserver des versions compatibles des dépendances.
- Vérifier la présence du fichier best_model.joblib.
- Configurer les logs du Backend.
- Ne pas exposer les traces d'erreurs internes aux utilisateurs.
- Charger uniquement des fichiers Joblib de confiance.
- Limiter la taille des requêtes selon les besoins du service.
- Éviter de recalculer les features dans le Frontend.

## 13. Intégration avec Streamlit

Sara pourra utiliser requests pour communiquer avec FastAPI.

Exemple de fonction cliente :

```python
import requests

API_URL = "http://localhost:8000"


def get_prediction(payload):

    response = requests.post(
        f"{API_URL}/v1/predict",
        json=payload,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def get_forecast(payload):

    response = requests.post(
        f"{API_URL}/v1/forecast",
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    return response.json()


def get_metrics():

    response = requests.get(
        f"{API_URL}/v1/metrics",
        timeout=10
    )

    response.raise_for_status()

    return response.json()
```

L'adresse de l'API devra être configurable lors du déploiement.

## 14. Limites du contrat

Le modèle ne prend actuellement en charge qu'un seul bâtiment.

Les fonctions Machine Learning reçoivent un historique numérique sans timestamps individuels. Elles ne peuvent donc pas vérifier seules la continuité chronologique de cet historique.

Cette continuité doit être garantie par la source des données ou par le Backend avant la construction de la requête.

Les températures utilisées lors de l'évaluation sont des températures historiques observées. En production, les températures futures devront provenir d'une source météorologique prévisionnelle ou être fournies par l'utilisateur.

Le modèle peut présenter des erreurs importantes lors de changements brusques de consommation.

Aucun intervalle de confiance n'est actuellement fourni par les fonctions de prédiction.

## 15. Statut

| Composant | Statut |
|---|---|
| Modèle Machine Learning | Implémenté et évalué |
| Prédiction H+1 | Implémentée et testée |
| Prévision H+1 à H+24 | Implémentée et testée |
| Métriques | Disponibles |
| Tests Data & ML | 89 réussis |
| Contrat API | Proposition documentée |
| Backend FastAPI | À intégrer |
| Interface Streamlit | À intégrer |
| Tests d'intégration API | À réaliser |

Ce contrat constitue une base de collaboration entre les trois membres du groupe. Toute modification des structures de requêtes ou de réponses devra être communiquée aux autres membres.