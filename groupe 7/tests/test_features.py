
"""
Tests unitaires du Feature Engineering EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
"""

import numpy as np
import pandas as pd
import pytest

from energicast.config import (
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    LAGS,
    ROLLING_WINDOWS,
    MIN_HISTORY_HOURS,
)

from energicast.features import build_features, get_X_y


@pytest.fixture
def sample_data():
    """Cree une serie horaire synthetique pour les tests."""

    return pd.DataFrame({
        "timestamp": pd.date_range(
            start="2016-01-01",
            periods=400,
            freq="h",
        ),
        "electricity_kwh": np.arange(
            100, 500, dtype=float
        ),
        "temperature": np.full(400, 15.0),
        "temperature_imputed": np.zeros(
            400, dtype=int
        ),
    })


def test_feature_dimensions(sample_data):
    """Verifie les dimensions du dataset enrichi."""

    result = build_features(sample_data)

    assert len(result) == (
        len(sample_data) - MIN_HISTORY_HOURS
    )

    assert len(result.columns) == 25


def test_feature_columns(sample_data):
    """Verifie la presence et l'ordre des features."""

    result = build_features(sample_data)

    expected_columns = [
        "timestamp",
        TARGET_COLUMN,
        *FEATURE_COLUMNS,
    ]

    assert result.columns.tolist() == expected_columns


def test_no_missing_values(sample_data):
    """Verifie l'absence de valeurs manquantes."""

    result = build_features(sample_data)

    assert not result.isna().any().any()


def test_lag_features(sample_data):
    """Verifie que les lags utilisent le passe."""

    result = build_features(sample_data)

    position = MIN_HISTORY_HOURS

    for lag in LAGS:

        expected = sample_data.iloc[
            position - lag
        ][TARGET_COLUMN]

        actual = result.iloc[0][f"lag_{lag}"]

        assert actual == pytest.approx(expected)


def test_rolling_mean(sample_data):
    """Verifie les moyennes mobiles historiques."""

    result = build_features(sample_data)

    position = MIN_HISTORY_HOURS

    for window in ROLLING_WINDOWS:

        expected = sample_data[TARGET_COLUMN].iloc[
            position - window:position
        ].mean()

        actual = result.iloc[0][
            f"rolling_mean_{window}"
        ]

        assert actual == pytest.approx(expected)


def test_rolling_std(sample_data):
    """Verifie les ecarts-types mobiles historiques."""

    result = build_features(sample_data)

    position = MIN_HISTORY_HOURS

    for window in ROLLING_WINDOWS:

        expected = sample_data[TARGET_COLUMN].iloc[
            position - window:position
        ].std()

        actual = result.iloc[0][
            f"rolling_std_{window}"
        ]

        assert actual == pytest.approx(expected)


def test_no_target_leakage(sample_data):
    """Modifier la cible ne doit pas modifier ses features."""

    original = build_features(sample_data)

    modified_data = sample_data.copy()

    modified_data.loc[
        MIN_HISTORY_HOURS:, TARGET_COLUMN
    ] += 10000

    modified = build_features(modified_data)

    pd.testing.assert_series_equal(
        original.loc[0, FEATURE_COLUMNS],
        modified.loc[0, FEATURE_COLUMNS],
    )


def test_calendar_features(sample_data):
    """Verifie les variables calendaires."""

    result = build_features(sample_data)

    first_row = result.iloc[0]

    assert first_row["hour"] == 0
    assert first_row["day_of_week"] == 4
    assert first_row["month"] == 1
    assert first_row["is_weekend"] == 0


def test_cyclical_features(sample_data):
    """Verifie les bornes des encodages cycliques."""

    result = build_features(sample_data)

    columns = [
        "hour_sin",
        "hour_cos",
        "day_sin",
        "day_cos",
        "month_sin",
        "month_cos",
    ]

    assert (result[columns] >= -1).all().all()
    assert (result[columns] <= 1).all().all()


def test_get_X_y(sample_data):
    """Verifie la separation des features et de la cible."""

    result = build_features(sample_data)

    X, y = get_X_y(result)

    assert X.shape[1] == 23
    assert len(X) == len(y)
    assert TARGET_COLUMN not in X.columns
    assert "timestamp" not in X.columns


def test_insufficient_history(sample_data):
    """Verifie le rejet d'un historique insuffisant."""

    short_data = sample_data.iloc[
        :MIN_HISTORY_HOURS
    ].copy()

    with pytest.raises(
        ValueError,
        match="Historique insuffisant",
    ):
        build_features(short_data)
