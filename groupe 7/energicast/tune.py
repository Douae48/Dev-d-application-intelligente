
"""
Optimisation des hyperparametres EnergiCast.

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
from sklearn.model_selection import (
    RandomizedSearchCV,
    TimeSeriesSplit,
)
from xgboost import XGBRegressor

from energicast.config import (
    FEATURE_COLUMNS,
    MODELS_DIR,
    RANDOM_STATE,
    TARGET_COLUMN,
    TIMESTAMP_COLUMN,
)
from energicast.features import get_X_y
from energicast.metrics import evaluate_predictions
from energicast.train import load_training_data

N_ITER = 12
N_SPLITS = 3


def get_search_spaces():
    """Definit les modeles et les espaces de recherche."""

    return {

        "random_forest": {

            "model": RandomForestRegressor(
                random_state=RANDOM_STATE,
                n_jobs=4,
            ),

            "params": {

                "n_estimators": [
                    100, 200, 300
                ],

                "max_depth": [
                    8, 12, 15, 20
                ],

                "min_samples_split": [
                    2, 5, 10
                ],

                "min_samples_leaf": [
                    1, 2, 4
                ],

                "max_features": [
                    0.7, 1.0, "sqrt"
                ],
            },
        },

        "xgboost": {

            "model": XGBRegressor(
                objective="reg:squarederror",
                random_state=RANDOM_STATE,
                n_jobs=4,
                tree_method="hist",
                verbosity=0,
            ),

            "params": {

                "n_estimators": [
                    200, 300, 500, 700
                ],

                "max_depth": [
                    3, 4, 5, 6, 8
                ],

                "learning_rate": [
                    0.01, 0.03, 0.05, 0.1
                ],

                "subsample": [
                    0.7, 0.8, 0.9, 1.0
                ],

                "colsample_bytree": [
                    0.7, 0.8, 1.0
                ],

                "min_child_weight": [
                    1, 3, 5
                ],

                "reg_alpha": [
                    0, 0.1, 1.0
                ],

                "reg_lambda": [
                    1, 3, 5, 10
                ],
            },
        },
    }


def negative_clipped_mae(
    estimator,
    X,
    y,
):
    """Score MAE negatif avec predictions positives."""

    predictions = np.maximum(
        estimator.predict(X),
        0,
    )

    return -float(
        np.mean(
            np.abs(
                np.asarray(y) - predictions
            )
        )
    )


def tune_models(train, validation):
    """Optimise les modeles uniquement sur Train."""

    X_train, y_train = get_X_y(train)

    X_val, y_val = get_X_y(validation)

    cv = TimeSeriesSplit(
        n_splits=N_SPLITS
    )

    spaces = get_search_spaces()

    results = []

    tuned_models = {}

    predictions = validation[
        [
            TIMESTAMP_COLUMN,
            TARGET_COLUMN,
        ]
    ].copy()

    for model_name, config in spaces.items():

        print("\n" + "=" * 60)
        print("OPTIMISATION :", model_name)
        print("=" * 60)

        search = RandomizedSearchCV(

            estimator=config["model"],

            param_distributions=config["params"],

            n_iter=N_ITER,

            scoring=negative_clipped_mae,

            cv=cv,

            random_state=RANDOM_STATE,

            n_jobs=1,

            verbose=2,

            refit=True,

            error_score="raise",
        )

        start_time = time.perf_counter()

        search.fit(
            X_train,
            y_train,
        )

        tuning_time = (
            time.perf_counter() - start_time
        )

        best_model = search.best_estimator_

        y_train_pred = np.maximum(
            best_model.predict(X_train),
            0,
        )

        y_val_pred = np.maximum(
            best_model.predict(X_val),
            0,
        )

        train_metrics = evaluate_predictions(
            y_train,
            y_train_pred,
        )

        val_metrics = evaluate_predictions(
            y_val,
            y_val_pred,
        )
        from energicast.tracking import training
        training(model_name+'_tuned',best_model,train_metrics,val_metrics,X_train)


        result = {

            "model": model_name,

            "cv_mae": float(
                -search.best_score_
            ),

            "train_mae": train_metrics["mae"],

            "val_mae": val_metrics["mae"],

            "val_rmse": val_metrics["rmse"],

            "val_r2": val_metrics["r2"],

            "val_mape": val_metrics["mape"],

            "mae_gap": (
                val_metrics["mae"]
                - train_metrics["mae"]
            ),

            "tuning_time_seconds": tuning_time,

            "best_params": search.best_params_,
        }

        results.append(result)

        tuned_models[model_name] = best_model

        predictions[
            f"{model_name}_tuned"
        ] = y_val_pred

        print("\nMeilleurs hyperparametres :")

        print(
            json.dumps(
                search.best_params_,
                indent=4,
            )
        )

        print(
            f"\nMAE CV : "
            f"{-search.best_score_:.4f} kWh"
        )

        print(
            f"MAE Train : "
            f"{train_metrics['mae']:.4f} kWh"
        )

        print(
            f"MAE Validation : "
            f"{val_metrics['mae']:.4f} kWh"
        )

        print(
            f"RMSE Validation : "
            f"{val_metrics['rmse']:.4f} kWh"
        )

        print(
            f"R2 Validation : "
            f"{val_metrics['r2']:.4f}"
        )

        print(
            f"MAPE Validation : "
            f"{val_metrics['mape']:.4f} %"
        )

        print(
            f"Temps d'optimisation : "
            f"{tuning_time:.2f} secondes"
        )

        cv_results = pd.DataFrame(
            search.cv_results_
        )

        cv_results.to_csv(
            MODELS_DIR
            / f"{model_name}_cv_results.csv",
            index=False,
        )

    results_df = pd.DataFrame(results)

    return (
        tuned_models,
        results_df,
        predictions,
    )


def compare_initial_models(results):
    """Compare les modeles optimises et initiaux."""

    initial_path = (
        MODELS_DIR / "training_results.csv"
    )

    initial = pd.read_csv(initial_path)

    initial_mae = initial.set_index(
        "model"
    )["val_mae"].to_dict()

    baseline_path = (
        MODELS_DIR / "baseline_metrics.json"
    )

    with baseline_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        baseline = json.load(file)

    baseline_mae = float(
        baseline["best_baseline"]["mae"]
    )

    results = results.copy()

    results["initial_mae"] = (
        results["model"].map(initial_mae)
    )

    results["baseline_mae"] = baseline_mae

    results["tuning_improvement_pct"] = (

        (
            results["initial_mae"]
            - results["val_mae"]
        )

        / results["initial_mae"]

        * 100
    )

    results["baseline_improvement_pct"] = (

        (
            baseline_mae
            - results["val_mae"]
        )

        / baseline_mae

        * 100
    )

    results["tuning_improved"] = (
        results["val_mae"]
        < results["initial_mae"]
    )

    return results.sort_values(
        "val_mae"
    ).reset_index(drop=True)


def save_tuning_results(
    models,
    results,
    predictions,
):
    """Sauvegarde les modeles et les resultats."""

    candidates_dir = (
        MODELS_DIR / "candidates"
    )

    candidates_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    for name, model in models.items():

        joblib.dump(
            model,
            candidates_dir
            / f"{name}_tuned.joblib",
        )

    results.to_csv(
        MODELS_DIR / "tuning_results.csv",
        index=False,
    )

    predictions.to_csv(
        MODELS_DIR / "tuned_predictions.csv",
        index=False,
    )

    summary = {

        "search_method": "RandomizedSearchCV",

        "cv_strategy": "TimeSeriesSplit",

        "cv_splits": N_SPLITS,

        "iterations_per_model": N_ITER,

        "optimization_dataset": "train",

        "evaluation_dataset": "validation",

        "selection_metric": "mae",

        "feature_columns": FEATURE_COLUMNS,

        "best_tuned_candidate": (
            results.iloc[0].to_dict()
        ),

        "results": results.to_dict(
            orient="records"
        ),
    }

    with (
        MODELS_DIR / "tuning_summary.json"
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

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 60)
    print("ENERGICAST - OPTIMISATION")
    print("=" * 60)

    train, validation = load_training_data()

    print("\nTrain :", train.shape)

    print("Validation :", validation.shape)

    print("Nombre de folds :", N_SPLITS)

    print(
        "Configurations par modele :",
        N_ITER,
    )

    print(
        "Nombre total de fits CV :",
        N_ITER * N_SPLITS * 2,
    )

    models, results, predictions = tune_models(
        train,
        validation,
    )

    results = compare_initial_models(
        results
    )

    print("\n" + "=" * 60)
    print("COMPARAISON APRES OPTIMISATION")
    print("=" * 60)

    columns = [

        "model",

        "cv_mae",

        "initial_mae",

        "val_mae",

        "val_rmse",

        "val_r2",

        "val_mape",

        "tuning_improvement_pct",

        "baseline_improvement_pct",

        "tuning_improved",
    ]

    print(
        results[columns]
        .round(4)
        .to_string(index=False)
    )

    save_tuning_results(
        models,
        results,
        predictions,
    )

    print("\nModeles optimises sauvegardes.")

    print("Optimisation terminee avec succes.")
