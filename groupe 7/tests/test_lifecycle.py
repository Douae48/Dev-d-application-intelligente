import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from energicast.config import FEATURE_COLUMNS, PROCESSED_DIR
from energicast.data import load_data, validate_data
from energicast.features import build_features
from energicast.monitoring import drift
from energicast.predict import load_model
from energicast.retrain import acceptable, prepare

AUTH = {"X-API-Key": "test-client"}
ADMIN = {"X-API-Key": "test-admin"}


def test_security(monkeypatch):
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        assert c.get("/v1/model/info").status_code == 401
        assert c.get("/v1/model/info", headers=ADMIN).status_code == 401
        assert c.get("/v1/model/info", headers=AUTH).status_code == 200
        monkeypatch.delenv("ENERGICAST_API_KEY")
        assert c.get("/v1/model/info", headers=AUTH).status_code == 503


def test_dashboard():
    with TestClient(app, headers=AUTH) as c:
        history = c.get("/v1/history").json()
        req = dict(
            history=[row["electricity_kwh"] for row in history],
            timestamp="2018-01-01T00:00:00",
            temperature=6.0,
        )
        why = c.post("/v1/explain", json=req).json()
        pred = c.post("/v1/predict", json=req).json()
        assert sum(why["contributions_kwh"].values()) + why[
            "base_kwh"
        ] == pytest.approx(pred["prediction_kwh"])
        assert len(c.get("/v1/evaluation").json()) == 2607
        assert c.get("/v1/monitoring").json()["predictions"] == 1
        assert c.get("/openapi.json").status_code == 200


def test_observations():
    with TestClient(app) as c:
        row = dict(
            timestamp="2020-01-01T01:00:00", electricity_kwh=140.0, temperature=5
        )
        url = "/v1/observations"
        assert c.post(url, json=[row], headers=AUTH).status_code == 401
        assert c.post(url, json=[row, row], headers=ADMIN).status_code == 409
        assert c.post(url, json=[row], headers=ADMIN).status_code == 200
        assert (
            c.post(url, json=[dict(row, electricity_kwh=-1)], headers=ADMIN).status_code
            == 422
        )
        stats = c.get("/v1/monitoring", headers=AUTH).json()
        assert stats["observations"] == 1 and stats["invalid"] == 1
        assert stats["drift"]["state"] == "insufficient"


def test_drift():
    ref = load_data()
    assert drift(ref, ref)["state"] == "ok"
    assert drift(ref.tail(168).assign(electricity_kwh=950), ref)["state"] == "alert"


def test_data_causality():
    raw = load_data().head(240).copy()
    with pytest.raises(ValueError):
        validate_data(raw.drop(index=50))
    before = build_features(raw.copy())
    raw.loc[239, "electricity_kwh"] += 100
    pd.testing.assert_frame_equal(
        before[FEATURE_COLUMNS], build_features(raw)[FEATURE_COLUMNS]
    )
    with pytest.raises(ValueError):
        prepare(raw)


def test_model_gate():
    df = pd.read_csv(PROCESSED_DIR / "test.csv")
    y = df.electricity_kwh
    error = (load_model().predict(df[FEATURE_COLUMNS]) - y).abs().mean()
    assert error < 0.9 * (y - df.lag_24).abs().mean() and error < 5.47
    scores = dict(
        mae=4, current_mae=5, daily_mae=8, recursive_mae=12, current_recursive_mae=14
    )
    assert acceptable(scores)
    assert not acceptable(dict(scores, mae=6))
    assert not acceptable(dict(scores, recursive_mae=15))
