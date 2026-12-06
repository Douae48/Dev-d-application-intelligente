
import numpy as np
import pandas as pd
import pytest

from energicast.config import (
    FEATURE_COLUMNS,
    MIN_HISTORY_HOURS,
    BUILDING_ID,
    LAGS,
    ROLLING_WINDOWS,
)

from energicast.predict import (
    validate_prediction_inputs,
    build_prediction_features,
    predict_one_hour,
)


class DummyModel:

    def predict(self, X):
        return X["lag_1"].to_numpy()


class InvalidModel:

    def __init__(self, value):
        self.value = value

    def predict(self, X):
        return np.array([self.value])


@pytest.fixture
def history():
    return np.arange(
        100,
        100 + MIN_HISTORY_HOURS,
        dtype=float,
    )


@pytest.fixture
def timestamp():
    return pd.Timestamp("2017-12-31 12:00:00")


def test_valid_inputs(history, timestamp):
    h, t, temp = validate_prediction_inputs(
        history,
        timestamp,
        15.0,
    )

    assert len(h) == MIN_HISTORY_HOURS
    assert t == timestamp
    assert temp == 15.0


def test_feature_dimensions(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    assert X.shape == (1, 23)


def test_feature_order(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    assert list(X.columns) == FEATURE_COLUMNS


def test_features_are_finite(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    assert np.isfinite(X.to_numpy()).all()


def test_lag_features(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    for lag in LAGS:
        assert X.iloc[0][f"lag_{lag}"] == history[-lag]


def test_rolling_means(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    for window in ROLLING_WINDOWS:
        expected = np.mean(history[-window:])

        assert X.iloc[0][
            f"rolling_mean_{window}"
        ] == pytest.approx(expected)


def test_rolling_std(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    for window in ROLLING_WINDOWS:
        expected = np.std(
            history[-window:], ddof=1
        )

        assert X.iloc[0][
            f"rolling_std_{window}"
        ] == pytest.approx(expected)


def test_calendar_features(history, timestamp):
    X = build_prediction_features(
        history, timestamp, 15.0
    )

    assert X.iloc[0]["hour"] == 12
    assert X.iloc[0]["day_of_week"] == 6
    assert X.iloc[0]["month"] == 12
    assert X.iloc[0]["is_weekend"] == 1
    assert X.iloc[0]["temperature"] == 15.0


def test_insufficient_history(history, timestamp):
    with pytest.raises(ValueError):
        build_prediction_features(
            history[:-1], timestamp, 15.0
        )


def test_invalid_history_dimensions(history, timestamp):
    with pytest.raises(ValueError):
        build_prediction_features(
            history.reshape(1, -1),
            timestamp,
            15.0,
        )


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, -1])
def test_invalid_history(history, timestamp, value):
    history[0] = value

    with pytest.raises(ValueError):
        build_prediction_features(
            history, timestamp, 15.0
        )


@pytest.mark.parametrize("temperature", [np.nan, np.inf, -np.inf])
def test_invalid_temperature(history, timestamp, temperature):
    with pytest.raises(ValueError):
        build_prediction_features(
            history, timestamp, temperature
        )


@pytest.mark.parametrize(
    "timestamp",
    [
        "invalid",
        pd.NaT,
        "2017-12-31 12:30:00",
        "2017-12-31T12:00:00+00:00",
    ],
)
def test_invalid_timestamp(history, timestamp):
    with pytest.raises(ValueError):
        build_prediction_features(
            history, timestamp, 15.0
        )


def test_prediction_response(history, timestamp):
    result = predict_one_hour(
        history=history,
        timestamp=timestamp,
        temperature=15.0,
        model=DummyModel(),
    )

    assert result["building_id"] == BUILDING_ID
    assert result["timestamp"] == timestamp.isoformat()
    assert result["prediction_kwh"] == history[-1]
    assert result["horizon_hours"] == 1
    assert result["model"] == "random_forest_tuned"


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, -1])
def test_invalid_model_prediction(history, timestamp, value):
    with pytest.raises(ValueError):
        predict_one_hour(
            history=history,
            timestamp=timestamp,
            temperature=15.0,
            model=InvalidModel(value),
        )


def test_history_not_modified(history, timestamp):
    original = history.copy()

    predict_one_hour(
        history,
        timestamp,
        15.0,
        model=DummyModel(),
    )

    np.testing.assert_array_equal(
        history, original
    )
