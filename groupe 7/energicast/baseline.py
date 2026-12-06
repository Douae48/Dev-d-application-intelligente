
"""
Modeles de reference du projet EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import json

import pandas as pd

from energicast.config import (
    PROCESSED_DIR,
    MODELS_DIR,
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
)

from energicast.metrics import evaluate_predictions


BASELINES = {
    "naive_hourly": "lag_1",
    "naive_daily": "lag_24",
    "naive_weekly": "lag_168",
}


def load_validation_data() -> pd.DataFrame:
    """Charge uniquement les donnees de validation."""

    path = PROCESSED_DIR / "validation.csv"

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset de validation introuvable : {path}"
        )

    return pd.read_csv(
        path,
        parse_dates=[TIMESTAMP_COLUMN],
    )


def evaluate_baselines(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Evalue les trois modeles de reference."""

    required_columns = [
        TARGET_COLUMN,
        *BASELINES.values(),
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

    results = []

    y_true = df[TARGET_COLUMN]

    for model_name, feature_name in BASELINES.items():

        y_pred = df[feature_name]

        metrics = evaluate_predictions(
            y_true,
            y_pred,
        )

        results.append({
            "model": model_name,
            "feature": feature_name,
            **metrics,
        })

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "mae",
        ascending=True,
    ).reset_index(drop=True)

    return results_df


def save_baseline_results(
    df: pd.DataFrame,
    results: pd.DataFrame,
) -> None:
    """Sauvegarde les metriques et les predictions."""

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    metrics_csv_path = (
        MODELS_DIR / "baseline_results.csv"
    )

    results.to_csv(
        metrics_csv_path,
        index=False,
    )

    best_baseline = results.iloc[0].to_dict()

    summary = {
        "evaluation_dataset": "validation",
        "forecast_horizon_hours": 1,
        "evaluation_strategy": "rolling_one_step",
        "observations": int(len(df)),
        "selection_metric": "mae",
        "best_baseline": best_baseline,
        "results": results.to_dict(
            orient="records"
        ),
    }

    metrics_json_path = (
        MODELS_DIR / "baseline_metrics.json"
    )

    with metrics_json_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        )

    predictions = df[
        [
            TIMESTAMP_COLUMN,
            TARGET_COLUMN,
        ]
    ].copy()

    for model_name, feature_name in BASELINES.items():

        predictions[model_name] = (
            df[feature_name].to_numpy()
        )

    predictions_path = (
        MODELS_DIR / "baseline_predictions.csv"
    )

    predictions.to_csv(
        predictions_path,
        index=False,
    )


if __name__ == "__main__":

    df = load_validation_data()

    print("=" * 60)
    print("ENERGICAST - EVALUATION DES BASELINES")
    print("=" * 60)

    print("\nEnsemble : Validation")
    print("Observations :", len(df))

    print(
        "Date de debut :",
        df[TIMESTAMP_COLUMN].min(),
    )

    print(
        "Date de fin :",
        df[TIMESTAMP_COLUMN].max(),
    )

    results = evaluate_baselines(df)

    print("\nResultats des baselines :\n")

    print(
        results.round(4).to_string(
            index=False
        )
    )

    best = results.iloc[0]

    print("\n" + "=" * 60)
    print("MEILLEURE BASELINE")
    print("=" * 60)

    print("Modele :", best["model"])
    print("Feature :", best["feature"])
    print(f"MAE : {best['mae']:.4f} kWh")
    print(f"RMSE : {best['rmse']:.4f} kWh")
    print(f"R2 : {best['r2']:.4f}")

    if pd.notna(best["mape"]):
        print(f"MAPE : {best['mape']:.4f} %")
    else:
        print("MAPE : N/A")

    save_baseline_results(
        df,
        results,
    )

    print("\nFichiers sauvegardes :")

    for filename in [
        "baseline_results.csv",
        "baseline_metrics.json",
        "baseline_predictions.csv",
    ]:
        print(MODELS_DIR / filename)

    print("\nEvaluation terminee avec succes.")
