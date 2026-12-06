
"""
Feature Engineering du projet EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import numpy as np
import pandas as pd

from energicast.config import (
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    FEATURE_COLUMNS,
    FEATURES_DATA_PATH,
    LAGS,
    ROLLING_WINDOWS,
    MIN_HISTORY_HOURS,
)

from energicast.data import load_data, validate_data


def add_calendar_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Ajoute les variables calendaires."""

    df = df.copy()

    timestamp = df[TIMESTAMP_COLUMN]

    df["hour"] = timestamp.dt.hour
    df["day_of_week"] = timestamp.dt.day_of_week
    df["month"] = timestamp.dt.month

    df["is_weekend"] = (
        df["day_of_week"] >= 5
    ).astype(int)

    return df


def add_cyclical_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Represente les cycles horaires et calendaires."""

    df = df.copy()

    df["hour_sin"] = np.sin(
        2 * np.pi * df["hour"] / 24
    )

    df["hour_cos"] = np.cos(
        2 * np.pi * df["hour"] / 24
    )

    df["day_sin"] = np.sin(
        2 * np.pi * df["day_of_week"] / 7
    )

    df["day_cos"] = np.cos(
        2 * np.pi * df["day_of_week"] / 7
    )

    df["month_sin"] = np.sin(
        2 * np.pi * (df["month"] - 1) / 12
    )

    df["month_cos"] = np.cos(
        2 * np.pi * (df["month"] - 1) / 12
    )

    return df


def add_lag_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Ajoute les consommations historiques."""

    df = df.copy()

    for lag in LAGS:

        df[f"lag_{lag}"] = (
            df[TARGET_COLUMN].shift(lag)
        )

    return df


def add_rolling_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Calcule les statistiques mobiles sans fuite de donnees."""

    df = df.copy()

    past_consumption = df[TARGET_COLUMN].shift(1)

    for window in ROLLING_WINDOWS:

        rolling = past_consumption.rolling(
            window=window,
            min_periods=window,
        )

        df[f"rolling_mean_{window}"] = rolling.mean()

        df[f"rolling_std_{window}"] = rolling.std()

    return df


def build_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Construit toutes les variables explicatives."""

    validate_data(df)

    if len(df) <= MIN_HISTORY_HOURS:
        raise ValueError(
            "Historique insuffisant pour construire les features."
        )

    df = add_calendar_features(df)

    df = add_cyclical_features(df)

    df = add_lag_features(df)

    df = add_rolling_features(df)

    # Les premieres observations ne disposent pas
    # d'un historique suffisant.
    df = df.iloc[MIN_HISTORY_HOURS:].copy()

    selected_columns = [
        TIMESTAMP_COLUMN,
        TARGET_COLUMN,
        *FEATURE_COLUMNS,
    ]

    df = df[selected_columns].reset_index(drop=True)

    if df.isna().any().any():
        raise ValueError(
            "Des valeurs manquantes subsistent dans les features."
        )

    if not np.isfinite(df[FEATURE_COLUMNS]).all().all():
        raise ValueError(
            "Des valeurs non finies ont ete detectees."
        )

    return df


def get_X_y(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """Separe les variables explicatives et la cible."""

    X = df[FEATURE_COLUMNS].copy()

    y = df[TARGET_COLUMN].copy()

    return X, y


def save_features(df: pd.DataFrame) -> None:
    """Sauvegarde le dataset enrichi."""

    FEATURES_DATA_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        FEATURES_DATA_PATH,
        index=False,
    )


if __name__ == "__main__":

    df = load_data()

    print("Dataset initial :", df.shape)

    features_df = build_features(df)

    X, y = get_X_y(features_df)

    save_features(features_df)

    print("\nFeature Engineering termine avec succes.")

    print("Dataset enrichi :", features_df.shape)

    print("Observations supprimees :", len(df) - len(features_df))

    print("Nombre de features :", len(FEATURE_COLUMNS))

    print("Dimensions de X :", X.shape)

    print("Dimensions de y :", y.shape)

    print(
        "Valeurs manquantes :",
        features_df.isna().sum().sum(),
    )

    print(
        "Date de debut :",
        features_df[TIMESTAMP_COLUMN].min(),
    )

    print(
        "Date de fin :",
        features_df[TIMESTAMP_COLUMN].max(),
    )

    print("\nListe des features :")

    for i, feature in enumerate(FEATURE_COLUMNS, start=1):
        print(f"{i}. {feature}")

    print("\nPremieres observations :")

    print(features_df.head())

    print("\nDataset sauvegarde :")
    print(FEATURES_DATA_PATH)
