import sqlite3
from datetime import datetime
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from backend.schemas import Consumption, PredictRequest, Temperature, validate_timestamp
from backend.security import administrator, authenticated
from energicast import monitoring
from energicast.config import CLEAN_DATA_PATH, MODELS_DIR
from energicast.explain import explain
from energicast.release import info

router = APIRouter(prefix="/v1", dependencies=[Depends(authenticated)])
admin = APIRouter(prefix="/v1", dependencies=[Depends(administrator)])


@router.get("/model/info")
def metadata():
    return info()


@router.get("/monitoring")
def monitoring_report():
    return monitoring.report()


@router.get("/history")
def history(
    end: datetime = datetime(2017, 12, 31, 23),
    hours: Annotated[int, Query(ge=1, le=8760)] = 168,
):
    if end.tzinfo or end.minute or end.second or end.microsecond:
        raise HTTPException(422, "Utiliser une heure locale entière")
    df = pd.read_csv(CLEAN_DATA_PATH, parse_dates=["timestamp"])
    with monitoring.db() as c:
        observations = monitoring.observations(c)
    if len(observations):
        df = (
            pd.concat([df, observations])
            .drop_duplicates("timestamp", keep="last")
            .sort_values("timestamp")
        )
    df = df[df.timestamp <= end].tail(hours)
    if df.empty:
        raise HTTPException(422, "Historique absent")
    return df[["timestamp", "electricity_kwh", "temperature"]].to_dict("records")


@router.get("/evaluation")
def evaluation():
    return pd.read_csv(MODELS_DIR / "test_predictions.csv").to_dict("records")


@router.post("/explain")
def explanation(req: PredictRequest):
    if req.building_id != info()["building_id"]:
        raise HTTPException(422, "Bâtiment inconnu")
    return explain(req.history, req.timestamp, req.temperature)


class Reading(BaseModel):
    timestamp: str
    electricity_kwh: Consumption
    temperature: Temperature

    @field_validator("timestamp")
    @classmethod
    def real_hour(cls, v):
        dt = datetime.fromisoformat(validate_timestamp(v))
        if dt.tzinfo or dt > datetime.now():
            raise ValueError("Heure locale passée requise")
        return dt.isoformat()


@admin.post("/observations")
def ingest(rows: Annotated[list[Reading], Field(min_length=1, max_length=8760)]):
    try:
        monitoring.observe(
            [(r.timestamp, r.electricity_kwh, r.temperature) for r in rows]
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Doublon horaire, lot refusé") from exc
    # Signal immediately after ingestion, even when no dashboard is open.
    import logging

    logger = logging.getLogger("energicast.observations")
    try:
        state = monitoring.report()
    except (OSError, sqlite3.Error, ValueError):
        logger.exception("Monitoring indisponible après insertion")
        return {"accepted": len(rows), "monitoring": "unavailable"}
    for warning in state["alerts"]:
        logger.warning("%s", warning)
    return {"accepted": len(rows), "alerts": state["alerts"], "drift": state["drift"]}
