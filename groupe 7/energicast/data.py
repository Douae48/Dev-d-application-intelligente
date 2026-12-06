
"""
Chargement et validation des donnees EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from energicast.config import (
    CLEAN_DATA_PATH,
    EDA_SUMMARY_PATH,
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    FREQUENCY,
)


REQUIRED_COLUMNS = [
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    "temperature_imputed",
]


def validate_data(df: pd.DataFrame) -> None:
    """Verifie la qualite et la coherence des donnees."""

    if df.empty:
        raise ValueError("Le dataset est vide.")

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Colonnes manquantes : {missing_columns}"
        )

    if df[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError(
            "Le dataset contient des valeurs manquantes."
        )

    if not pd.api.types.is_datetime64_any_dtype(
        df[TIMESTAMP_COLUMN]
    ):
        raise ValueError(
            "La colonne timestamp doit etre de type datetime."
        )

    if df[TIMESTAMP_COLUMN].duplicated().any():
        raise ValueError(
            "Des timestamps dupliques ont ete detectes."
        )

    if not df[TIMESTAMP_COLUMN].is_monotonic_increasing:
        raise ValueError(
            "Les donnees ne sont pas triees chronologiquement."
        )

    for column in [TARGET_COLUMN, TEMPERATURE_COLUMN]:

        if not pd.api.types.is_numeric_dtype(df[column]):
            raise ValueError(
                f"La colonne {column} doit etre numerique."
            )

        if not np.isfinite(df[column]).all():
            raise ValueError(
                f"Valeurs non finies dans {column}."
            )

    if (df[TARGET_COLUMN] < 0).any():
        raise ValueError(
            "Des consommations negatives ont ete detectees."
        )

    if not df["temperature_imputed"].isin([0, 1]).all():
        raise ValueError(
            "temperature_imputed doit contenir 0 ou 1."
        )

    expected_timestamps = pd.date_range(
        start=df[TIMESTAMP_COLUMN].min(),
        end=df[TIMESTAMP_COLUMN].max(),
        freq=FREQUENCY,
    )

    actual_timestamps = pd.DatetimeIndex(
        df[TIMESTAMP_COLUMN]
    )

    if not actual_timestamps.equals(expected_timestamps):
        raise ValueError(
            "La serie temporelle horaire est incomplete "
            "ou irreguliere."
        )


def load_data(
    path: str | Path = CLEAN_DATA_PATH,
) -> pd.DataFrame:
    """Charge et valide le dataset nettoye."""

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset introuvable : {path}"
        )

    df = pd.read_csv(path)

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Colonnes manquantes : {missing_columns}"
        )

    df[TIMESTAMP_COLUMN] = pd.to_datetime(
        df[TIMESTAMP_COLUMN],
        errors="raise",
    )

    for column in [
        TARGET_COLUMN,
        TEMPERATURE_COLUMN,
        "temperature_imputed",
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="raise",
        )

    df = df.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    validate_data(df)

    df["temperature_imputed"] = (
        df["temperature_imputed"].astype(int)
    )

    return df


def load_eda_summary(
    path: str | Path = EDA_SUMMARY_PATH,
) -> dict:
    """Charge le resume JSON de l'analyse exploratoire."""

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Resume EDA introuvable : {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_data_info(df: pd.DataFrame) -> dict:
    """Retourne les principales informations du dataset."""

    return {
        "observations": int(len(df)),
        "columns": int(len(df.columns)),
        "start_date": str(df[TIMESTAMP_COLUMN].min()),
        "end_date": str(df[TIMESTAMP_COLUMN].max()),
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_timestamps": int(
            df[TIMESTAMP_COLUMN].duplicated().sum()
        ),
        "imputed_temperatures": int(
            df["temperature_imputed"].sum()
        ),
        "total_consumption_kwh": round(
            float(df[TARGET_COLUMN].sum()), 2
        ),
        "mean_consumption_kwh": round(
            float(df[TARGET_COLUMN].mean()), 2
        ),
    }


if __name__ == "__main__":

    df = load_data()

    print("Dataset charge et valide avec succes.")

    print("\nInformations du dataset :")

    for key, value in get_data_info(df).items():
        print(f"{key} : {value}")

    print("\nPremieres observations :")
    print(df.head())

    print("\nTypes des colonnes :")
    print(df.dtypes)

    summary = load_eda_summary()

    print("\nResume EDA charge avec succes.")
    print("Batiment :", summary["building"]["building_id"])
