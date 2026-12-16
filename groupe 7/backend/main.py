
import json
import logging
import time

from contextlib import asynccontextmanager
from typing import Annotated
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator
)

from energicast.predict import load_model, predict_one_hour
from energicast.forecast import forecast_recursive
from energicast.config import MODELS_DIR


# ==========================================
# 1. CONFIGURATION DES LOGS
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("energicast.backend")

BUILDING_ID = "Hog_office_Bill"
MODEL_NAME = "random_forest_tuned"


# ==========================================
# 2. CYCLE DE VIE ET CONFIGURATION API
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    try:
        load_model()
        logger.info("Modèle ML chargé au démarrage")

    except Exception:
        logger.exception(
            "Modèle indisponible au démarrage"
        )

    yield

    logger.info("Arrêt du service EnergiCast")


app = FastAPI(
    title="EnergiCast API",
    description="API intelligente de prévision énergétique",
    version="1.0.0",
    lifespan=lifespan
)


# ==========================================
# 3. MIDDLEWARE DE JOURNALISATION
# ==========================================

@app.middleware("http")
async def log_requests(request: Request, call_next):

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration = time.perf_counter() - start_time

        logger.info(
            "%s %s | Status: %s | Duration: %.3fs",
            request.method,
            request.url.path,
            response.status_code,
            duration
        )

        return response

    except Exception:
        logger.exception(
            "Erreur interne | %s %s",
            request.method,
            request.url.path
        )
        raise


# ==========================================
# 4. SCHEMAS DE VALIDATION
# ==========================================

Consumption = Annotated[
    float, Field(ge=0, allow_inf_nan=False)
]

Temperature = Annotated[
    float, Field(allow_inf_nan=False)
]


def validate_timestamp(value: str) -> str:

    try:
        dt = datetime.fromisoformat(value)

    except ValueError:
        raise ValueError("Format de date invalide")

    if dt.tzinfo is not None:
        raise ValueError(
            "La date doit être sans fuseau horaire"
        )

    if (
        dt.minute != 0
        or dt.second != 0
        or dt.microsecond != 0
    ):
        raise ValueError(
            "La date doit être alignée à l'heure"
        )

    return value


class PredictRequest(BaseModel):

    building_id: str = BUILDING_ID
    timestamp: str
    temperature: Temperature

    history: list[Consumption] = Field(
        min_length=168,
        max_length=168
    )

    @field_validator("timestamp")
    @classmethod
    def check_timestamp(cls, value):
        return validate_timestamp(value)


class ForecastRequest(BaseModel):

    building_id: str = BUILDING_ID
    start_timestamp: str

    history: list[Consumption] = Field(
        min_length=168,
        max_length=168
    )

    future_temperatures: list[Temperature] = Field(
        min_length=1,
        max_length=24
    )

    horizon: int = Field(
        ge=1,
        le=24,
        strict=True
    )

    @field_validator("start_timestamp")
    @classmethod
    def check_timestamp(cls, value):
        return validate_timestamp(value)

    @model_validator(mode="after")
    def check_temperatures(self):

        if len(self.future_temperatures) != self.horizon:
            raise ValueError(
                "Le nombre de températures doit correspondre à l'horizon"
            )

        return self


# ==========================================
# 5. VALIDATION DU BATIMENT
# ==========================================

def check_building(value):

    if value != BUILDING_ID:

        logger.warning(
            "Bâtiment non supporté demandé"
        )

        raise HTTPException(
            status_code=422,
            detail="Bâtiment non supporté"
        )


# ==========================================
# 6. HEALTH CHECK
# ==========================================

@app.get("/health", tags=["System"])
def health():

    try:
        load_model()

        logger.info("Health check réussi")

        return {
            "status": "healthy",
            "model_loaded": True,
            "model": MODEL_NAME,
            "building_id": BUILDING_ID
        }

    except Exception:

        logger.exception("Modèle ML indisponible")

        raise HTTPException(
            status_code=503,
            detail="Modèle indisponible"
        )


# ==========================================
# 7. PREDICTION H+1
# ==========================================

@app.post("/v1/predict", tags=["Prediction"])
def predict(req: PredictRequest):

    check_building(req.building_id)

    try:

        result = predict_one_hour(
            req.history,
            req.timestamp,
            req.temperature
        )

        logger.info(
            "Prédiction H+1 réussie | Bâtiment: %s",
            req.building_id
        )

        return result

    except ValueError as exc:

        logger.warning(
            "Données de prédiction invalides"
        )

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except OSError:

        logger.exception(
            "Ressource du modèle indisponible"
        )

        raise HTTPException(
            status_code=503,
            detail="Modèle indisponible"
        )

    except Exception:

        logger.exception(
            "Erreur interne pendant la prédiction"
        )

        raise HTTPException(
            status_code=500,
            detail="Erreur interne de prédiction"
        )


# ==========================================
# 8. PREVISION DE 1 A 24 HEURES
# ==========================================

@app.post("/v1/forecast", tags=["Forecast"])
def forecast(req: ForecastRequest):

    check_building(req.building_id)

    try:

        result = forecast_recursive(
            req.history,
            req.start_timestamp,
            req.future_temperatures,
            req.horizon
        )

        logger.info(
            "Prévision réussie | Bâtiment: %s | Horizon: %sh",
            req.building_id,
            req.horizon
        )

        return result

    except ValueError as exc:

        logger.warning(
            "Données de prévision invalides"
        )

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except OSError:

        logger.exception(
            "Ressource du modèle indisponible"
        )

        raise HTTPException(
            status_code=503,
            detail="Modèle indisponible"
        )

    except Exception:

        logger.exception(
            "Erreur interne pendant la prévision"
        )

        raise HTTPException(
            status_code=500,
            detail="Erreur interne de prévision"
        )


# ==========================================
# 9. METRIQUES DU MODELE
# ==========================================

@app.get("/v1/metrics", tags=["Metrics"])
def metrics():

    try:

        ml_metrics = json.loads(
            (MODELS_DIR / "metrics.json").read_text(
                encoding="utf-8"
            )
        )

        forecast_metrics = json.loads(
            (MODELS_DIR / "forecast_summary.json").read_text(
                encoding="utf-8"
            )
        )

        recursive = next(
            item
            for item in forecast_metrics["global_metrics"]
            if item["model"] == "random_forest_recursive"
        )

        persistence = next(
            item
            for item in forecast_metrics["global_metrics"]
            if item["model"] == "naive_persistence"
        )

        result = {
            "building_id": ml_metrics["building_id"],
            "model": ml_metrics["candidate_name"],
            "number_of_features": ml_metrics["number_of_features"],

            "one_hour": {
                "observations": ml_metrics["test_observations"],
                **ml_metrics["test_metrics"],
                "baseline_mae": ml_metrics["test_baseline"]["mae"],
                "improvement_pct": ml_metrics["test_mae_improvement_pct"]
            },

            "recursive_forecast": {
                "horizon_hours": forecast_metrics["horizon_hours"],
                "windows": forecast_metrics["windows"],
                "observations": recursive["observations"],
                "mae": recursive["mae"],
                "rmse": recursive["rmse"],
                "r2": recursive["r2"],
                "mape": recursive["mape"],
                "persistence_baseline_mae": persistence["mae"],
                "improvement_pct": recursive["improvement_pct"]
            },

            "daily_total": forecast_metrics["daily_total_metrics"],

            "temperature_source": forecast_metrics["temperature_source"]
        }

        logger.info(
            "Métriques du modèle récupérées"
        )

        return result

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        StopIteration
    ):

        logger.exception(
            "Métriques du modèle indisponibles"
        )

        raise HTTPException(
            status_code=503,
            detail="Métriques indisponibles"
        )
