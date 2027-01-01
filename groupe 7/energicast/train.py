
"""
Entrainement des modeles Machine Learning EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from energicast.config import (
    FEATURE_COLUMNS,
    MODELS_DIR,
    PROCESSED_DIR,
    RANDOM_STATE,
    TARGET_COLUMN,
    TIMESTAMP_COLUMN,
)
from energicast.features import get_X_y
from energicast.metrics import evaluate_predictions


def load_training_data():
    """Charge uniquement Train et Validation."""

    train_path = PROCESSED_DIR / "train.csv"

    validation_path = (
        PROCESSED_DIR / "validation.csv"
    )

    for path in [train_path, validation_path]:

        if not path.is_file():
            raise FileNotFoundError(
                f"Dataset introuvable : {path}"
            )

    train = pd.read_csv(
        train_path,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    validation = pd.read_csv(
        validation_path,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    if (
        train[TIMESTAMP_COLUMN].max()
        >= validation[TIMESTAMP_COLUMN].min()
    ):
        raise ValueError(
            "Chevauchement entre Train et Validation."
        )

    return train, validation


def get_models() -> dict:
    """Initialise les trois modeles candidats."""

    models = {

        "linear_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),

        "random_forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=4,
        ),

        "xgboost": XGBRegressor(
            objective="reg:squarederror",
            n_estimators=300,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=RANDOM_STATE,
            n_jobs=4,
            tree_method="hist",
            verbosity=0,
        ),
    }

    return models


def train_models(
    train: pd.DataFrame,
    validation: pd.DataFrame,
):
    """Entraine et evalue les modeles candidats."""

    X_train, y_train = get_X_y(train)

    X_val, y_val = get_X_y(validation)

    models = get_models()

    trained_models = {}

    results = []

    predictions = validation[
        [
            TIMESTAMP_COLUMN,
            TARGET_COLUMN,
        ]
    ].copy()

    for model_name, model in models.items():

        print("\n" + "=" * 60)
        print("ENTRAINEMENT :", model_name)
        print("=" * 60)

        start_time = time.perf_counter()

        model.fit(X_train, y_train)

        training_time = (
            time.perf_counter() - start_time
        )

        y_train_pred = model.predict(X_train)

        y_val_pred = model.predict(X_val)

        # La consommation ne peut pas etre negative.
        y_train_pred = np.maximum(
            y_train_pred, 0
        )

        y_val_pred = np.maximum(
            y_val_pred, 0
        )

        train_metrics = evaluate_predictions(
            y_train,
            y_train_pred,
        )

        val_metrics = evaluate_predictions(
            y_val,
            y_val_pred,
        )

        result = {
            "model": model_name,

            "train_mae": train_metrics["mae"],
            "train_rmse": train_metrics["rmse"],
            "train_r2": train_metrics["r2"],
            "train_mape": train_metrics["mape"],

            "val_mae": val_metrics["mae"],
            "val_rmse": val_metrics["rmse"],
            "val_r2": val_metrics["r2"],
            "val_mape": val_metrics["mape"],

            "training_time_seconds": training_time,

            "mae_gap": (
                val_metrics["mae"]
                - train_metrics["mae"]
            ),
        }

        results.append(result)

        from energicast.tracking import training
        training(model_name,model,train_metrics,val_metrics,X_train)
        trained_models[model_name] = model

        predictions[model_name] = y_val_pred

        print(
            f"Temps d'entrainement : "
            f"{training_time:.4f} secondes"
        )

        print("\nMetriques Train :")

        for name, value in train_metrics.items():

            if value is None:
                print(f"{name.upper()} : N/A")
            else:
                print(
                    f"{name.upper()} : {value:.4f}"
                )

        print("\nMetriques Validation :")

        for name, value in val_metrics.items():

            if value is None:
                print(f"{name.upper()} : N/A")
            else:
                print(
                    f"{name.upper()} : {value:.4f}"
                )

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "val_mae"
    ).reset_index(drop=True)

    return (
        trained_models,
        results_df,
        predictions,
    )


def compare_with_baseline(
    results: pd.DataFrame,
) -> pd.DataFrame:
    """Compare les modeles avec la meilleure baseline."""

    baseline_path = (
        MODELS_DIR / "baseline_metrics.json"
    )

    if not baseline_path.is_file():
        raise FileNotFoundError(
            "Les resultats des baselines sont introuvables."
        )

    with baseline_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        baseline_summary = json.load(file)

    baseline_mae = float(
        baseline_summary["best_baseline"]["mae"]
    )

    if baseline_mae <= 0:
        raise ValueError(
            "Le MAE de reference doit etre positif."
        )

    results = results.copy()

    results["baseline_mae"] = baseline_mae

    results["mae_improvement_pct"] = (
        (
            baseline_mae
            - results["val_mae"]
        )
        / baseline_mae
        * 100
    )

    results["beats_baseline"] = (
        results["val_mae"] < baseline_mae
    )

    return results


def save_training_results(
    trained_models: dict,
    results: pd.DataFrame,
    predictions: pd.DataFrame,
    train_size: int,
    validation_size: int,
) -> None:
    """Sauvegarde les modeles candidats et les resultats."""

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    candidates_dir = (
        MODELS_DIR / "candidates"
    )

    candidates_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    for model_name, model in trained_models.items():

        model_path = (
            candidates_dir / f"{model_name}.joblib"
        )

        joblib.dump(model, model_path)

    results.to_csv(
        MODELS_DIR / "training_results.csv",
        index=False,
    )

    predictions.to_csv(
        MODELS_DIR / "validation_predictions.csv",
        index=False,
    )

    records = (
        results.astype(object)
        .where(pd.notna(results), None)
        .to_dict(orient="records")
    )

    summary = {
        "evaluation_dataset": "validation",
        "evaluation_strategy": "rolling_one_step",
        "forecast_horizon_hours": 1,
        "selection_metric": "mae",
        "train_observations": train_size,
        "validation_observations": validation_size,
        "number_of_features": len(FEATURE_COLUMNS),
        "feature_columns": FEATURE_COLUMNS,
        "best_candidate": records[0],
        "results": records,
    }

    with (
        MODELS_DIR / "training_summary.json"
    ).open(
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


if __name__ == "__main__":

    print("=" * 60)
    print("ENERGICAST - ENTRAINEMENT MACHINE LEARNING")
    print("=" * 60)

    train, validation = load_training_data()

    print("\nTrain :", train.shape)

    print("Validation :", validation.shape)

    print(
        "Nombre de features :",
        len(FEATURE_COLUMNS),
    )

    models, results, predictions = train_models(
        train,
        validation,
    )

    results = compare_with_baseline(results)

    print("\n" + "=" * 60)
    print("COMPARAISON DES MODELES")
    print("=" * 60)

    display_columns = [
        "model",
        "train_mae",
        "val_mae",
        "val_rmse",
        "val_r2",
        "val_mape",
        "mae_improvement_pct",
        "beats_baseline",
    ]

    print(
        results[display_columns]
        .round(4)
        .to_string(index=False)
    )

    best = results.iloc[0]

    print("\n" + "=" * 60)
    print("MEILLEUR MODELE ML CANDIDAT")
    print("=" * 60)

    print("Modele :", best["model"])

    print(
        f"MAE Validation : "
        f"{best['val_mae']:.4f} kWh"
    )

    print(
        f"MAE Baseline : "
        f"{best['baseline_mae']:.4f} kWh"
    )

    print(
        f"Amelioration du MAE : "
        f"{best['mae_improvement_pct']:.4f} %"
    )

    print(
        "Meilleur que la baseline :",
        bool(best["beats_baseline"]),
    )

    save_training_results(
        models,
        results,
        predictions,
        len(train),
        len(validation),
    )

    print("\nModeles candidats sauvegardes.")

    print("\nFichiers generes :")

    for filename in [
        "training_results.csv",
        "training_summary.json",
        "validation_predictions.csv",
    ]:
        print(MODELS_DIR / filename)

    print("\nEntrainement termine avec succes.")
