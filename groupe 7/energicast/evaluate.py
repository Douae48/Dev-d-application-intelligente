
"""
Selection et evaluation finale du modele EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone

from energicast.baseline import evaluate_baselines
from energicast.config import (
    BUILDING_ID,
    FEATURE_COLUMNS,
    FORECAST_HORIZON,
    MODELS_DIR,
    PROCESSED_DIR,
    ROOT_DIR,
    SITE_ID,
    TARGET_COLUMN,
    TIMESTAMP_COLUMN,
)
from energicast.features import get_X_y
from energicast.metrics import evaluate_predictions
from energicast.train import load_training_data

OUTPUT=ROOT_DIR/"runtime"/"evaluation"
MODEL_PATH=OUTPUT/"best_model.joblib"
METRICS_PATH=OUTPUT/"metrics.json"


def load_candidate_results():
    """Charge les resultats des cinq candidats."""

    initial_path = (
        MODELS_DIR / "training_results.csv"
    )

    tuned_path = (
        MODELS_DIR / "tuning_results.csv"
    )

    initial = pd.read_csv(initial_path)

    tuned = pd.read_csv(tuned_path)

    initial["candidate"] = initial["model"]

    initial["version"] = "initial"

    tuned["candidate"] = (
        tuned["model"] + "_tuned"
    )

    tuned["version"] = "tuned"

    columns = [
        "candidate",
        "model",
        "version",
        "val_mae",
        "val_rmse",
        "val_r2",
        "val_mape",
    ]

    candidates = pd.concat(
        [
            initial[columns],
            tuned[columns],
        ],
        ignore_index=True,
    )

    candidates = candidates.sort_values(
        ["val_mae", "val_rmse"]
    ).reset_index(drop=True)

    return candidates


def select_best_candidate(candidates):
    """Selectionne le meilleur candidat selon le MAE."""

    if candidates.empty:
        raise ValueError(
            "Aucun candidat disponible."
        )

    best = candidates.iloc[0]

    candidate_name = best["candidate"]

    model_path = (
        MODELS_DIR
        / "candidates"
        / f"{candidate_name}.joblib"
    )

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Modele introuvable : {model_path}"
        )

    model = joblib.load(model_path)

    return best, model


def load_test_data():
    """Charge le dataset de test final."""

    path = PROCESSED_DIR / "test.csv"

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset introuvable : {path}"
        )

    return pd.read_csv(
        path,
        parse_dates=[TIMESTAMP_COLUMN],
    )


def refit_final_model(
    candidate_model,
    train,
    validation,
):
    """Reentraine le candidat sur Train + Validation."""

    combined = pd.concat(
        [train, validation],
        ignore_index=True,
    )

    combined = combined.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    if combined[TIMESTAMP_COLUMN].duplicated().any():

        raise ValueError(
            "Timestamps dupliques dans Train + Validation."
        )

    X, y = get_X_y(combined)

    final_model = clone(candidate_model)

    start_time = time.perf_counter()

    final_model.fit(X, y)

    training_time = (
        time.perf_counter() - start_time
    )

    return (
        final_model,
        combined,
        training_time,
    )


def evaluate_final_model(
    model,
    test,
):
    """Evalue le modele final sur Test."""

    X_test, y_test = get_X_y(test)

    y_pred = np.maximum(
        model.predict(X_test),
        0,
    )

    metrics = evaluate_predictions(
        y_test,
        y_pred,
    )

    predictions = test[
        [
            TIMESTAMP_COLUMN,
            TARGET_COLUMN,
        ]
    ].copy()

    predictions["prediction"] = y_pred

    predictions["residual"] = (
        predictions[TARGET_COLUMN]
        - predictions["prediction"]
    )

    predictions["absolute_error"] = (
        predictions["residual"].abs()
    )

    predictions["naive_hourly"] = (
        test["lag_1"].to_numpy()
    )

    predictions["naive_daily"] = (
        test["lag_24"].to_numpy()
    )

    predictions["naive_weekly"] = (
        test["lag_168"].to_numpy()
    )

    return metrics, predictions


def save_feature_importance(model):
    """Sauvegarde l'importance des variables."""

    if hasattr(model, "feature_importances_"):

        values = model.feature_importances_

        importance_type = "impurity_based"

    elif hasattr(model, "named_steps"):

        estimator = model.named_steps["model"]

        if not hasattr(estimator, "coef_"):
            return None

        values = np.abs(
            estimator.coef_
        ).ravel()

        importance_type = (
            "absolute_standardized_coefficient"
        )

    else:

        return None

    importance = pd.DataFrame({

        "feature": FEATURE_COLUMNS,

        "importance": values,

    })

    total = importance["importance"].sum()

    if total > 0:

        importance["importance_pct"] = (
            importance["importance"]
            / total
            * 100
        )

    else:

        importance["importance_pct"] = 0.0

    importance["importance_type"] = (
        importance_type
    )

    importance = importance.sort_values(
        "importance",
        ascending=False,
    ).reset_index(drop=True)

    importance.to_csv(
        OUTPUT / "feature_importance.csv",
        index=False,
    )

    return importance


def save_final_artifacts(
    model,
    best,
    candidates,
    combined,
    test,
    metrics,
    predictions,
    baseline_results,
    training_time,
):
    """Sauvegarde le modele final et ses metriques."""

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model,
        MODEL_PATH,
    )

    candidates.to_csv(
        OUTPUT / "candidate_ranking.csv",
        index=False,
    )

    predictions.to_csv(
        OUTPUT / "test_predictions.csv",
        index=False,
    )

    baseline_results.to_csv(
        OUTPUT / "test_baseline_results.csv",
        index=False,
    )

    # La reference est fixee avant evaluation Test :
    # naive_hourly, meilleure baseline sur Validation.

    baseline = baseline_results.loc[
        baseline_results["model"] == "naive_hourly"
    ].iloc[0]

    baseline_mae = float(
        baseline["mae"]
    )

    improvement = None

    if baseline_mae > 0:

        improvement = (
            (baseline_mae - metrics["mae"])
            / baseline_mae
            * 100
        )

    summary = {

        "building_id": BUILDING_ID,

        "site_id": SITE_ID,

        "model_name": str(best["model"]),

        "candidate_name": str(best["candidate"]),

        "model_version": str(best["version"]),

        "selection_metric": "mae",

        "forecast_horizon_hours": FORECAST_HORIZON,

        "evaluation_strategy": "rolling_one_step",

        "target": TARGET_COLUMN,

        "unit": "kWh",

        "feature_columns": FEATURE_COLUMNS,

        "number_of_features": len(FEATURE_COLUMNS),

        "training_observations": len(combined),

        "test_observations": len(test),

        "training_start": str(
            combined[TIMESTAMP_COLUMN].min()
        ),

        "training_end": str(
            combined[TIMESTAMP_COLUMN].max()
        ),

        "test_start": str(
            test[TIMESTAMP_COLUMN].min()
        ),

        "test_end": str(
            test[TIMESTAMP_COLUMN].max()
        ),

        "validation_metrics_before_refit": {

            "mae": float(best["val_mae"]),

            "rmse": float(best["val_rmse"]),

            "r2": float(best["val_r2"]),

            "mape": float(best["val_mape"]),
        },

        "test_metrics": metrics,

        "test_baseline": {

            "model": "naive_hourly",

            "mae": baseline_mae,

            "rmse": float(baseline["rmse"]),

            "r2": float(baseline["r2"]),

            "mape": (
                float(baseline["mape"])
                if pd.notna(baseline["mape"])
                else None
            ),
        },

        "test_mae_improvement_pct": improvement,

        "training_time_seconds": training_time,

        "negative_predictions_clipped": True,

        "model_parameters": model.get_params(
            deep=False
        ),
    }

    with METRICS_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
            default=str,
        )

    return summary


def verify_saved_model(
    model,
    test,
):
    """Verifie le modele apres sauvegarde Joblib."""

    loaded_model = joblib.load(
        MODEL_PATH
    )

    X_test, _ = get_X_y(test)

    sample = X_test.iloc[:10]

    original_predictions = model.predict(
        sample
    )

    loaded_predictions = loaded_model.predict(
        sample
    )

    np.testing.assert_allclose(
        original_predictions,
        loaded_predictions,
        rtol=1e-10,
        atol=1e-10,
    )

    print(
        "\nVerification Joblib : OK"
    )


if __name__ == "__main__":

    print("=" * 60)
    print("ENERGICAST - EVALUATION FINALE")
    print("=" * 60)

    candidates = load_candidate_results()

    print("\nClassement des candidats :\n")

    print(
        candidates.round(4).to_string(
            index=False
        )
    )

    best, candidate_model = (
        select_best_candidate(candidates)
    )

    print("\nModele selectionne :", best["candidate"])

    print(
        f"MAE Validation : "
        f"{best['val_mae']:.4f} kWh"
    )

    print("\nHyperparametres retenus :")

    print(
        json.dumps(
            candidate_model.get_params(
                deep=False
            ),
            indent=4,
            default=str,
        )
    )

    train, validation = load_training_data()

    final_model, combined, training_time = (
        refit_final_model(
            candidate_model,
            train,
            validation,
        )
    )

    print("\nReentrainement termine.")

    print(
        "Observations Train + Validation :",
        len(combined),
    )

    print(
        f"Temps de reentrainement : "
        f"{training_time:.4f} secondes"
    )

    test = load_test_data()

    if (
        combined[TIMESTAMP_COLUMN].max()
        >= test[TIMESTAMP_COLUMN].min()
    ):

        raise ValueError(
            "Chevauchement entre entrainement et Test."
        )

    print("\nObservations Test :", len(test))

    metrics, predictions = (
        evaluate_final_model(
            final_model,
            test,
        )
    )

    baseline_results = evaluate_baselines(
        test
    )

    print("\n" + "=" * 60)
    print("PERFORMANCES FINALES SUR TEST")
    print("=" * 60)

    for name, value in metrics.items():

        if value is None:

            print(f"{name.upper()} : N/A")

        else:

            print(
                f"{name.upper()} : {value:.4f}"
            )

    print("\nBaselines sur Test :\n")

    print(
        baseline_results.round(4).to_string(
            index=False
        )
    )

    from energicast.config import PROCESSED_DIR
    from energicast.tracking import track
    track("final-"+str(best["candidate"]),final_model,metrics,combined[FEATURE_COLUMNS], [PROCESSED_DIR/(s+".csv") for s in ("train","validation","test")],register=True,tags={"purpose":"evaluation"})
    summary = save_final_artifacts(
        final_model,
        best,
        candidates,
        combined,
        test,
        metrics,
        predictions,
        baseline_results,
        training_time,
    )

    improvement = summary[
        "test_mae_improvement_pct"
    ]

    if improvement is not None:

        print(
            "\nAmelioration par rapport "
            "a la baseline horaire : "
            f"{improvement:.4f} %"
        )

    importance = save_feature_importance(
        final_model
    )

    if importance is not None:

        print("\n" + "=" * 60)
        print("TOP 10 FEATURES")
        print("=" * 60)

        print(
            importance.head(10)
            .round(4)
            .to_string(index=False)
        )

    verify_saved_model(
        final_model,
        test,
    )

    model_size_mb = (
        MODEL_PATH.stat().st_size
        / (1024 ** 2)
    )

    print("\nModele final :", MODEL_PATH)

    print(
        f"Taille du modele : "
        f"{model_size_mb:.2f} Mo"
    )

    print("\nMetriques :", METRICS_PATH)

    print("\nEvaluation finale terminee avec succes.")
