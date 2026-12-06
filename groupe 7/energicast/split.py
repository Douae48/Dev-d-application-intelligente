
"""
Decoupage chronologique des donnees EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import json

import numpy as np
import pandas as pd

from energicast.config import (
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    FEATURE_COLUMNS,
    FEATURES_DATA_PATH,
    PROCESSED_DIR,
    TRAIN_RATIO,
    VALIDATION_RATIO,
    TEST_RATIO,
)

from energicast.features import get_X_y


def load_features() -> pd.DataFrame:
    """Charge le dataset enrichi."""

    if not FEATURES_DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset enrichi introuvable : {FEATURES_DATA_PATH}"
        )

    df = pd.read_csv(
        FEATURES_DATA_PATH,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    return df


def chronological_split(
    df: pd.DataFrame,
    train_ratio: float = TRAIN_RATIO,
    validation_ratio: float = VALIDATION_RATIO,
    test_ratio: float = TEST_RATIO,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Divise les donnees en respectant l'ordre temporel."""

    ratios = [
        train_ratio,
        validation_ratio,
        test_ratio,
    ]

    if not all(0 < ratio < 1 for ratio in ratios):
        raise ValueError(
            "Les ratios doivent etre compris entre 0 et 1."
        )

    if not np.isclose(sum(ratios), 1.0):
        raise ValueError(
            "La somme des ratios doit etre egale a 1."
        )

    required_columns = [
        TIMESTAMP_COLUMN,
        TARGET_COLUMN,
        *FEATURE_COLUMNS,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Colonnes manquantes : {missing_columns}"
        )

    if df[required_columns].isna().any().any():
        raise ValueError(
            "Le dataset contient des valeurs manquantes."
        )

    df = df.copy()

    df[TIMESTAMP_COLUMN] = pd.to_datetime(
        df[TIMESTAMP_COLUMN],
        errors="raise",
    )

    df = df.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    if df[TIMESTAMP_COLUMN].duplicated().any():
        raise ValueError(
            "Des timestamps dupliques ont ete detectes."
        )

    total = len(df)

    train_end = int(total * train_ratio)

    validation_end = (
        train_end + int(total * validation_ratio)
    )

    train = df.iloc[:train_end].copy()

    validation = df.iloc[
        train_end:validation_end
    ].copy()

    test = df.iloc[validation_end:].copy()

    validate_splits(train, validation, test)

    return train, validation, test


def validate_splits(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    test: pd.DataFrame,
) -> None:
    """Verifie la coherence temporelle des ensembles."""

    if train.empty or validation.empty or test.empty:
        raise ValueError(
            "Un des ensembles est vide."
        )

    if not (
        train[TIMESTAMP_COLUMN].max()
        < validation[TIMESTAMP_COLUMN].min()
    ):
        raise ValueError(
            "Chevauchement entre Train et Validation."
        )

    if not (
        validation[TIMESTAMP_COLUMN].max()
        < test[TIMESTAMP_COLUMN].min()
    ):
        raise ValueError(
            "Chevauchement entre Validation et Test."
        )


def get_split_info(df: pd.DataFrame) -> dict:
    """Retourne les informations d'un ensemble."""

    return {
        "observations": int(len(df)),
        "start_date": str(
            df[TIMESTAMP_COLUMN].min()
        ),
        "end_date": str(
            df[TIMESTAMP_COLUMN].max()
        ),
        "features": len(FEATURE_COLUMNS),
        "missing_values": int(
            df.isna().sum().sum()
        ),
    }


def save_splits(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    test: pd.DataFrame,
) -> None:
    """Sauvegarde les ensembles et leur resume."""

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    datasets = {
        "train": train,
        "validation": validation,
        "test": test,
    }

    total = sum(
        len(df) for df in datasets.values()
    )

    summary = {
        "total_observations": total,
        "split_strategy": "chronological",
        "datasets": {},
    }

    for name, df in datasets.items():

        path = PROCESSED_DIR / f"{name}.csv"

        df.to_csv(path, index=False)

        info = get_split_info(df)

        info["percentage"] = round(
            len(df) / total * 100, 2
        )

        summary["datasets"][name] = info

    summary_path = (
        PROCESSED_DIR / "split_summary.json"
    )

    with summary_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
        )


if __name__ == "__main__":

    df = load_features()

    print("Dataset enrichi :", df.shape)

    train, validation, test = chronological_split(df)

    datasets = {
        "TRAIN": train,
        "VALIDATION": validation,
        "TEST": test,
    }

    for name, dataset in datasets.items():

        X, y = get_X_y(dataset)

        print("\n" + "=" * 50)
        print(name)
        print("=" * 50)

        print("Observations :", len(dataset))

        print(
            "Pourcentage :",
            round(len(dataset) / len(df) * 100, 2),
            "%",
        )

        print(
            "Date de debut :",
            dataset[TIMESTAMP_COLUMN].min(),
        )

        print(
            "Date de fin :",
            dataset[TIMESTAMP_COLUMN].max(),
        )

        print("Dimensions X :", X.shape)
        print("Dimensions y :", y.shape)

        print(
            "Valeurs manquantes :",
            dataset.isna().sum().sum(),
        )

    assert (
        len(train) + len(validation) + len(test)
        == len(df)
    )

    save_splits(train, validation, test)

    print("\nTous les controles sont valides.")

    print("Decoupage chronologique termine avec succes.")

    print("\nFichiers sauvegardes :")

    for filename in [
        "train.csv",
        "validation.csv",
        "test.csv",
        "split_summary.json",
    ]:
        print(PROCESSED_DIR / filename)
