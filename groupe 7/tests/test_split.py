
"""
Tests unitaires du decoupage chronologique EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
"""

import numpy as np
import pandas as pd
import pytest

from energicast.config import (
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    FEATURE_COLUMNS,
)

from energicast.split import (
    chronological_split,
    validate_splits,
    get_split_info,
)


@pytest.fixture
def sample_features():
    """Cree un dataset synthetique de 1000 observations."""

    df = pd.DataFrame({
        TIMESTAMP_COLUMN: pd.date_range(
            start="2016-01-01",
            periods=1000,
            freq="h",
        ),
        TARGET_COLUMN: np.arange(
            1000, dtype=float
        ) + 100,
    })

    for feature in FEATURE_COLUMNS:
        df[feature] = 1.0

    return df


def test_split_sizes(sample_features):
    """Verifie les proportions 70/15/15."""

    train, validation, test = chronological_split(
        sample_features
    )

    assert len(train) == 700
    assert len(validation) == 150
    assert len(test) == 150


def test_no_data_loss(sample_features):
    """Verifie qu'aucune observation n'est perdue."""

    train, validation, test = chronological_split(
        sample_features
    )

    combined = pd.concat(
        [train, validation, test],
        ignore_index=True,
    )

    pd.testing.assert_frame_equal(
        combined,
        sample_features,
    )


def test_chronological_order(sample_features):
    """Verifie l'ordre temporel des ensembles."""

    train, validation, test = chronological_split(
        sample_features
    )

    assert (
        train[TIMESTAMP_COLUMN].max()
        < validation[TIMESTAMP_COLUMN].min()
    )

    assert (
        validation[TIMESTAMP_COLUMN].max()
        < test[TIMESTAMP_COLUMN].min()
    )


def test_no_timestamp_overlap(sample_features):
    """Verifie l'absence de timestamps communs."""

    train, validation, test = chronological_split(
        sample_features
    )

    train_dates = set(train[TIMESTAMP_COLUMN])

    validation_dates = set(
        validation[TIMESTAMP_COLUMN]
    )

    test_dates = set(test[TIMESTAMP_COLUMN])

    assert train_dates.isdisjoint(validation_dates)

    assert train_dates.isdisjoint(test_dates)

    assert validation_dates.isdisjoint(test_dates)


def test_temporal_continuity(sample_features):
    """Verifie la continuite entre les ensembles."""

    train, validation, test = chronological_split(
        sample_features
    )

    assert (
        validation[TIMESTAMP_COLUMN].min()
        - train[TIMESTAMP_COLUMN].max()
        == pd.Timedelta(hours=1)
    )

    assert (
        test[TIMESTAMP_COLUMN].min()
        - validation[TIMESTAMP_COLUMN].max()
        == pd.Timedelta(hours=1)
    )


def test_invalid_ratio_sum(sample_features):
    """Verifie le rejet des ratios invalides."""

    with pytest.raises(ValueError):

        chronological_split(
            sample_features,
            train_ratio=0.8,
            validation_ratio=0.2,
            test_ratio=0.2,
        )


def test_negative_ratio(sample_features):
    """Verifie le rejet d'un ratio negatif."""

    with pytest.raises(ValueError):

        chronological_split(
            sample_features,
            train_ratio=0.9,
            validation_ratio=0.2,
            test_ratio=-0.1,
        )


def test_duplicate_timestamps(sample_features):
    """Verifie le rejet des timestamps dupliques."""

    df = pd.concat(
        [
            sample_features,
            sample_features.iloc[[0]],
        ],
        ignore_index=True,
    )

    with pytest.raises(
        ValueError,
        match="timestamps dupliques",
    ):
        chronological_split(df)


def test_missing_values(sample_features):
    """Verifie le rejet des valeurs manquantes."""

    df = sample_features.copy()

    df.loc[0, TARGET_COLUMN] = np.nan

    with pytest.raises(
        ValueError,
        match="valeurs manquantes",
    ):
        chronological_split(df)


def test_missing_columns(sample_features):
    """Verifie le rejet des colonnes manquantes."""

    df = sample_features.drop(
        columns=["lag_1"]
    )

    with pytest.raises(
        ValueError,
        match="Colonnes manquantes",
    ):
        chronological_split(df)


def test_unsorted_data(sample_features):
    """Verifie le tri chronologique automatique."""

    shuffled = sample_features.sample(
        frac=1,
        random_state=42,
    )

    train, validation, test = chronological_split(
        shuffled
    )

    assert train[
        TIMESTAMP_COLUMN
    ].is_monotonic_increasing

    assert validation[
        TIMESTAMP_COLUMN
    ].is_monotonic_increasing

    assert test[
        TIMESTAMP_COLUMN
    ].is_monotonic_increasing


def test_empty_split(sample_features):
    """Verifie le rejet d'un ensemble vide."""

    empty = sample_features.iloc[:0]

    with pytest.raises(
        ValueError,
        match="ensembles est vide",
    ):
        validate_splits(
            empty,
            sample_features,
            sample_features,
        )

def test_split_info(sample_features):
    """Verifie les informations du resume."""

    train, _, _ = chronological_split(
        sample_features
    )

    info = get_split_info(train)

    assert info["observations"] == 700
    assert info["features"] == 23
    assert info["missing_values"] == 0
