
import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app, headers={"X-API-Key": "test-client"})


# ==========================================
# DONNEES DE TEST
# ==========================================

@pytest.fixture
def predict_payload():
    return {
        "building_id": "Hog_office_Bill",
        "timestamp": "2017-12-31T00:00:00",
        "temperature": -10.0,
        "history": [180.0] * 168
    }


@pytest.fixture
def forecast_payload():
    return {
        "building_id": "Hog_office_Bill",
        "start_timestamp": "2017-12-31T00:00:00",
        "history": [180.0] * 168,
        "future_temperatures": [-10.0] * 24,
        "horizon": 24
    }


# ==========================================
# TESTS HEALTH
# ==========================================

def test_health():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["model"] == "random_forest_tuned"
    assert data["building_id"] == "Hog_office_Bill"


# ==========================================
# TESTS METRICS
# ==========================================

def test_metrics():
    response = client.get("/v1/metrics")

    assert response.status_code == 200

    data = response.json()

    assert data["building_id"] == "Hog_office_Bill"
    assert data["model"] == "random_forest_tuned"
    assert data["number_of_features"] == 23

    assert "one_hour" in data
    assert "recursive_forecast" in data
    assert "daily_total" in data

    assert data["one_hour"]["mae"] >= 0
    assert data["recursive_forecast"]["mae"] >= 0
    assert data["recursive_forecast"]["horizon_hours"] == 24

    assert data["temperature_source"] == "observed_historical"


# ==========================================
# TESTS PREDICTION
# ==========================================

def test_predict_valid(predict_payload):
    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 200
    assert response.json()["prediction_kwh"] >= 0
    assert response.json()["horizon_hours"] == 1


def test_predict_short_history(predict_payload):
    predict_payload["history"] = [180.0] * 10

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_long_history(predict_payload):
    predict_payload["history"] = [180.0] * 169

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_negative_history(predict_payload):
    predict_payload["history"][0] = -100.0

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_invalid_temperature(predict_payload):
    predict_payload["temperature"] = "invalid"

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_invalid_timestamp(predict_payload):
    predict_payload["timestamp"] = "invalid-date"

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_unaligned_timestamp(predict_payload):
    predict_payload["timestamp"] = "2017-12-31T00:30:00"

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


def test_predict_unknown_building(predict_payload):
    predict_payload["building_id"] = "unknown"

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 422


# ==========================================
# TESTS FORECAST
# ==========================================

def test_forecast_24_hours(forecast_payload):
    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["forecasts"]) == 24
    assert data["horizon_hours"] == 24
    assert data["total_prediction_kwh"] >= 0


def test_forecast_one_hour(forecast_payload):
    forecast_payload["horizon"] = 1
    forecast_payload["future_temperatures"] = [-10.0]

    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 200
    assert len(response.json()["forecasts"]) == 1


@pytest.mark.parametrize("horizon", [0, 25])
def test_forecast_invalid_horizon(
    forecast_payload, horizon
):
    forecast_payload["horizon"] = horizon

    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 422


def test_forecast_temperature_mismatch(forecast_payload):
    forecast_payload["future_temperatures"] = [-10.0] * 5

    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 422


def test_forecast_total_consistency(forecast_payload):
    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 200

    data = response.json()

    total = sum(
        point["prediction_kwh"]
        for point in data["forecasts"]
    )

    assert data["total_prediction_kwh"] == pytest.approx(total)


# ==========================================
# TESTS DE GESTION DES PANNES
# ==========================================

def test_health_model_unavailable(monkeypatch):

    def unavailable_model():
        raise FileNotFoundError("Model not found")

    monkeypatch.setattr(
        "backend.main.load_model",
        unavailable_model
    )

    response = client.get("/health")

    assert response.status_code == 503


def test_predict_model_unavailable(
    monkeypatch, predict_payload
):

    def unavailable_model(*args, **kwargs):
        raise FileNotFoundError("Model not found")

    monkeypatch.setattr(
        "backend.main.predict_one_hour",
        unavailable_model
    )

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 503


def test_predict_internal_error(
    monkeypatch, predict_payload
):

    def internal_error(*args, **kwargs):
        raise RuntimeError("Unexpected error")

    monkeypatch.setattr(
        "backend.main.predict_one_hour",
        internal_error
    )

    response = client.post(
        "/v1/predict", json=predict_payload
    )

    assert response.status_code == 500


def test_forecast_model_unavailable(
    monkeypatch, forecast_payload
):

    def unavailable_model(*args, **kwargs):
        raise FileNotFoundError("Model not found")

    monkeypatch.setattr(
        "backend.main.forecast_recursive",
        unavailable_model
    )

    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 503


def test_forecast_internal_error(
    monkeypatch, forecast_payload
):

    def internal_error(*args, **kwargs):
        raise RuntimeError("Unexpected error")

    monkeypatch.setattr(
        "backend.main.forecast_recursive",
        internal_error
    )

    response = client.post(
        "/v1/forecast", json=forecast_payload
    )

    assert response.status_code == 500


# ==========================================
# TEST DE COHERENCE PREDICT / FORECAST H+1
# ==========================================

def test_predict_forecast_consistency(
    predict_payload,
    forecast_payload
):

    forecast_payload["building_id"] = predict_payload["building_id"]

    forecast_payload["start_timestamp"] = predict_payload["timestamp"]

    forecast_payload["history"] = predict_payload["history"].copy()

    forecast_payload["horizon"] = 1

    forecast_payload["future_temperatures"] = [
        predict_payload["temperature"]
    ]

    predict_response = client.post(
        "/v1/predict",
        json=predict_payload
    )

    forecast_response = client.post(
        "/v1/forecast",
        json=forecast_payload
    )

    assert predict_response.status_code == 200
    assert forecast_response.status_code == 200

    prediction = predict_response.json()["prediction_kwh"]

    forecast = forecast_response.json()["forecasts"][0]["prediction_kwh"]

    assert prediction == pytest.approx(forecast)
