
import numpy as np
import pandas as pd
import pytest

from energicast.config import (
    BUILDING_ID,
    MIN_HISTORY_HOURS,
    MAX_FORECAST_HORIZON,
)

from energicast.predict import predict_one_hour
from energicast.forecast import forecast_recursive


class DummyRecursiveModel:

    def predict(self, X):
        return X["lag_1"].to_numpy() + 1.0


@pytest.fixture
def history():
    return np.arange(
        100,
        100 + MIN_HISTORY_HOURS,
        dtype=float,
    )


@pytest.fixture
def timestamp():
    return pd.Timestamp("2017-12-31 00:00:00")


@pytest.mark.parametrize("horizon", [1, 6, 12, 24])
def test_valid_horizons(history, timestamp, horizon):
    result = forecast_recursive(
        history=history,
        start_timestamp=timestamp,
        future_temperatures=[15.0] * horizon,
        horizon=horizon,
        model=DummyRecursiveModel(),
    )

    assert len(result["forecasts"]) == horizon
    assert result["horizon_hours"] == horizon
    assert result["building_id"] == BUILDING_ID
    assert result["strategy"] == "recursive"


def test_recursive_predictions(history, timestamp):
    result = forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    predictions = [
        item["prediction_kwh"]
        for item in result["forecasts"]
    ]

    expected = history[-1] + np.arange(1, 25)

    np.testing.assert_allclose(
        predictions, expected
    )


def test_forecast_timestamps(history, timestamp):
    result = forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    expected = pd.date_range(
        start=timestamp,
        periods=24,
        freq="h",
    )

    actual = pd.DatetimeIndex([
        item["timestamp"]
        for item in result["forecasts"]
    ])

    assert actual.equals(expected)

    assert result["start_timestamp"] == (
        expected[0].isoformat()
    )

    assert result["end_timestamp"] == (
        expected[-1].isoformat()
    )


def test_horizon_sequence(history, timestamp):
    result = forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    horizons = [
        item["horizon_hours"]
        for item in result["forecasts"]
    ]

    assert horizons == list(range(1, 25))


def test_forecast_statistics(history, timestamp):
    result = forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    predictions = [
        item["prediction_kwh"]
        for item in result["forecasts"]
    ]

    assert result["total_prediction_kwh"] == pytest.approx(
        np.sum(predictions)
    )

    assert result["average_prediction_kwh"] == pytest.approx(
        np.mean(predictions)
    )

    assert result["min_prediction_kwh"] == pytest.approx(
        np.min(predictions)
    )

    assert result["max_prediction_kwh"] == pytest.approx(
        np.max(predictions)
    )


def test_first_prediction_consistency(history, timestamp):
    model = DummyRecursiveModel()

    single = predict_one_hour(
        history,
        timestamp,
        15.0,
        model=model,
    )

    forecast = forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=model,
    )

    assert forecast["forecasts"][0][
        "prediction_kwh"
    ] == pytest.approx(single["prediction_kwh"])


def test_history_not_modified(history, timestamp):
    original = history.copy()

    forecast_recursive(
        history,
        timestamp,
        [15.0] * 24,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    np.testing.assert_array_equal(
        history, original
    )


def test_temperature_sequence(history, timestamp):
    temperatures = np.linspace(10, 20, 24)

    result = forecast_recursive(
        history,
        timestamp,
        temperatures,
        horizon=24,
        model=DummyRecursiveModel(),
    )

    actual = [
        item["temperature"]
        for item in result["forecasts"]
    ]

    np.testing.assert_allclose(
        actual, temperatures
    )


@pytest.mark.parametrize(
    "horizon",
    [0, -1, MAX_FORECAST_HORIZON + 1, 1.5, True, "24"],
)
def test_invalid_horizon(history, timestamp, horizon):
    with pytest.raises(ValueError):
        forecast_recursive(
            history,
            timestamp,
            [15.0] * 24,
            horizon=horizon,
            model=DummyRecursiveModel(),
        )


def test_insufficient_temperatures(history, timestamp):
    with pytest.raises(ValueError):
        forecast_recursive(
            history,
            timestamp,
            [15.0] * 12,
            horizon=24,
            model=DummyRecursiveModel(),
        )


def test_excess_temperatures(history, timestamp):
    with pytest.raises(ValueError):
        forecast_recursive(
            history,
            timestamp,
            [15.0] * 25,
            horizon=24,
            model=DummyRecursiveModel(),
        )


def test_invalid_temperature_dimensions(history, timestamp):
    with pytest.raises(ValueError):
        forecast_recursive(
            history,
            timestamp,
            [[15.0] * 24],
            horizon=24,
            model=DummyRecursiveModel(),
        )


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_invalid_temperatures(history, timestamp, value):
    temperatures = np.full(24, 15.0)
    temperatures[10] = value

    with pytest.raises(ValueError):
        forecast_recursive(
            history,
            timestamp,
            temperatures,
            horizon=24,
            model=DummyRecursiveModel(),
        )


def test_insufficient_history(history, timestamp):
    with pytest.raises(ValueError):
        forecast_recursive(
            history[:-1],
            timestamp,
            [15.0] * 24,
            horizon=24,
            model=DummyRecursiveModel(),
        )
