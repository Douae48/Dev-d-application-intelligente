import json
import time

import numpy as np
import pandas as pd

from energicast.config import (
    CLEAN_DATA_PATH,
    PROCESSED_DIR,
    MODELS_DIR,
    TIMESTAMP_COLUMN,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    MIN_HISTORY_HOURS,
    MAX_FORECAST_HORIZON,
)

from energicast.predict import load_model
from energicast.forecast import forecast_recursive
from energicast.metrics import evaluate_predictions


HORIZON = MAX_FORECAST_HORIZON
STRIDE = 24

PREDICTION_COLUMNS = {
    "random_forest_recursive": "prediction_kwh",
    "naive_persistence": "naive_persistence",
    "naive_daily": "naive_daily",
    "naive_weekly": "naive_weekly",
}


def load_evaluation_data():
    """Charge les donnees et identifie la periode Test."""

    df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    df = df.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    test = pd.read_csv(
        PROCESSED_DIR / "test.csv",
        parse_dates=[TIMESTAMP_COLUMN],
    )

    test_start = test[TIMESTAMP_COLUMN].min()
    test_end = test[TIMESTAMP_COLUMN].max()

    test_indices = df.index[
        (df[TIMESTAMP_COLUMN] >= test_start)
        & (df[TIMESTAMP_COLUMN] <= test_end)
    ].to_numpy()

    if len(test_indices) != len(test):
        raise ValueError(
            "Incoherence entre les donnees et Test."
        )

    expected_timestamps = pd.date_range(
        start=df[TIMESTAMP_COLUMN].iloc[0],
        periods=len(df),
        freq="h",
    )

    if not pd.DatetimeIndex(
        df[TIMESTAMP_COLUMN]
    ).equals(expected_timestamps):

        raise ValueError(
            "Les donnees horaires ne sont pas continues."
        )

    test_timestamps = pd.DatetimeIndex(
        test[TIMESTAMP_COLUMN]
    )

    if not pd.DatetimeIndex(
        df.iloc[test_indices][TIMESTAMP_COLUMN]
    ).equals(test_timestamps):

        raise ValueError(
            "Les timestamps Test sont incoherents."
        )

    return df, test_indices


def evaluate_recursive_windows(
    df,
    test_indices,
    model,
):
    """Evalue des fenetres completes de 24 heures."""

    records = []

    first_index = int(test_indices[0])
    last_index = int(test_indices[-1])

    if first_index < MIN_HISTORY_HOURS:
        raise ValueError(
            "Historique initial insuffisant."
        )

    origins = list(
        range(
            first_index,
            last_index - HORIZON + 2,
            STRIDE,
        )
    )

    if not origins:
        raise ValueError(
            "Aucune fenetre complete disponible."
        )

    total_windows = len(origins)

    print(
        "\nNombre de fenetres :",
        total_windows,
    )

    start_time = time.perf_counter()

    for window_id, origin in enumerate(
        origins,
        start=1,
    ):

        history_df = df.iloc[
            origin - MIN_HISTORY_HOURS:origin
        ]

        future_df = df.iloc[
            origin:origin + HORIZON
        ]

        history = history_df[
            TARGET_COLUMN
        ].to_numpy()

        temperatures = future_df[
            TEMPERATURE_COLUMN
        ].to_numpy()

        actual = future_df[
            TARGET_COLUMN
        ].to_numpy()

        start_timestamp = future_df.iloc[0][
            TIMESTAMP_COLUMN
        ]

        result = forecast_recursive(
            history=history,
            start_timestamp=start_timestamp,
            future_temperatures=temperatures,
            horizon=HORIZON,
            model=model,
        )

        for step, forecast in enumerate(
            result["forecasts"]
        ):

            prediction = forecast[
                "prediction_kwh"
            ]

            records.append({
                "window_id": window_id,

                "forecast_origin": (
                    start_timestamp
                    - pd.Timedelta(hours=1)
                ),

                "timestamp": pd.Timestamp(
                    forecast["timestamp"]
                ),

                "horizon_hours": step + 1,

                "temperature": float(
                    temperatures[step]
                ),

                "actual_kwh": float(
                    actual[step]
                ),

                "prediction_kwh": prediction,

                "residual": float(
                    actual[step] - prediction
                ),

                "absolute_error": float(
                    abs(actual[step] - prediction)
                ),

                # Derniere consommation connue
                # repetee sur les 24 heures

                "naive_persistence": float(
                    history[-1]
                ),

                # Meme heure du jour precedent

                "naive_daily": float(
                    history[-24 + step]
                ),

                # Meme heure de la semaine precedente

                "naive_weekly": float(
                    history[-168 + step]
                ),
            })

        if (
            window_id % 10 == 0
            or window_id == total_windows
        ):

            elapsed = (
                time.perf_counter()
                - start_time
            )

            print(
                f"Fenetre {window_id}/{total_windows}"
                f" - {elapsed:.2f} secondes"
            )

    predictions = pd.DataFrame(records)

    assert len(predictions) == (
        total_windows * HORIZON
    )

    assert not predictions.isna().any().any()

    assert (
        predictions["prediction_kwh"] >= 0
    ).all()

    return predictions


def compute_horizon_metrics(predictions):
    """Calcule les metriques pour chaque horizon."""

    results = []

    for horizon, group in predictions.groupby(
        "horizon_hours"
    ):

        y_true = group["actual_kwh"]

        for model_name, column in (
            PREDICTION_COLUMNS.items()
        ):

            metrics = evaluate_predictions(
                y_true,
                group[column],
            )

            results.append({
                "horizon_hours": int(horizon),
                "model": model_name,
                "observations": int(len(group)),
                **metrics,
            })

    return pd.DataFrame(results)


def compute_global_metrics(predictions):
    """Calcule les performances globales."""

    results = []

    for model_name, column in (
        PREDICTION_COLUMNS.items()
    ):

        metrics = evaluate_predictions(
            predictions["actual_kwh"],
            predictions[column],
        )

        results.append({
            "model": model_name,
            "observations": int(len(predictions)),
            **metrics,
        })

    results = pd.DataFrame(results)

    baseline_mae = results.loc[
        results["model"] == "naive_persistence",
        "mae",
    ].iloc[0]

    results["improvement_pct"] = (
        (baseline_mae - results["mae"])
        / baseline_mae
        * 100
    )

    return results.sort_values(
        "mae"
    ).reset_index(drop=True)


def compute_daily_totals(predictions):
    """Evalue les consommations totales sur 24 heures."""

    totals = predictions.groupby(
        "window_id"
    ).agg(
        start_timestamp=("timestamp", "min"),
        end_timestamp=("timestamp", "max"),
        actual_total_kwh=("actual_kwh", "sum"),
        predicted_total_kwh=("prediction_kwh", "sum"),
        persistence_total_kwh=("naive_persistence", "sum"),
        daily_baseline_total_kwh=("naive_daily", "sum"),
        weekly_baseline_total_kwh=("naive_weekly", "sum"),
    ).reset_index()

    totals["absolute_error_kwh"] = np.abs(
        totals["actual_total_kwh"]
        - totals["predicted_total_kwh"]
    )

    totals["percentage_error"] = (
        totals["absolute_error_kwh"]
        / totals["actual_total_kwh"]
        * 100
    )

    return totals


def save_results(
    predictions,
    horizon_metrics,
    global_metrics,
    daily_totals,
    test_observations,
    elapsed,
):
    """Sauvegarde les resultats de l'evaluation."""

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    files = {
        "forecast_predictions.csv": predictions,
        "forecast_horizon_metrics.csv": horizon_metrics,
        "forecast_global_metrics.csv": global_metrics,
        "forecast_daily_totals.csv": daily_totals,
    }

    for filename, dataframe in files.items():

        dataframe.to_csv(
            MODELS_DIR / filename,
            index=False,
        )

    rf_horizons = horizon_metrics.loc[
        horizon_metrics["model"]
        == "random_forest_recursive"
    ]

    daily_metrics = evaluate_predictions(
        daily_totals["actual_total_kwh"],
        daily_totals["predicted_total_kwh"],
    )

    summary = {
        "model": "random_forest_tuned",
        "strategy": "recursive",
        "evaluation_dataset": "test",
        "evaluation_method": "rolling_origin",
        "temperature_source": "observed_historical",
        "horizon_hours": HORIZON,
        "stride_hours": STRIDE,

        "test_observations": int(
            test_observations
        ),

        "windows": int(
            predictions["window_id"].nunique()
        ),

        "evaluated_predictions": int(
            len(predictions)
        ),

        "excluded_observations": int(
            test_observations - len(predictions)
        ),

        "execution_time_seconds": float(
            elapsed
        ),

        "global_metrics": (
            global_metrics.to_dict(
                orient="records"
            )
        ),

        "random_forest_horizon_metrics": (
            rf_horizons.to_dict(
                orient="records"
            )
        ),

        "daily_total_metrics": daily_metrics,
    }

    with (
        MODELS_DIR / "forecast_summary.json"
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
    print("ENERGICAST - EVALUATION MULTI-HORIZON")
    print("=" * 60)

    df, test_indices = load_evaluation_data()

    print(
        "\nObservations Test :",
        len(test_indices),
    )

    print("Horizon :", HORIZON)
    print("Stride :", STRIDE)
    print("Historique :", MIN_HISTORY_HOURS)

    print(
        "\nChargement du modele final..."
    )

    model = load_model()

    start_time = time.perf_counter()

    predictions = evaluate_recursive_windows(
        df=df,
        test_indices=test_indices,
        model=model,
    )

    elapsed = (
        time.perf_counter()
        - start_time
    )

    horizon_metrics = compute_horizon_metrics(
        predictions
    )

    global_metrics = compute_global_metrics(
        predictions
    )

    daily_totals = compute_daily_totals(
        predictions
    )

    print("\n" + "=" * 60)
    print("PERFORMANCES GLOBALES")
    print("=" * 60)

    print(
        global_metrics.round(4).to_string(
            index=False
        )
    )

    print("\n" + "=" * 60)
    print("PERFORMANCES PAR HORIZON - RANDOM FOREST")
    print("=" * 60)

    rf_horizons = horizon_metrics.loc[
        horizon_metrics["model"]
        == "random_forest_recursive"
    ]

    print(
        rf_horizons.round(4).to_string(
            index=False
        )
    )

    print("\n" + "=" * 60)
    print("COMPARAISON AUX HORIZONS PRINCIPAUX")
    print("=" * 60)

    selected_horizons = [
        1, 3, 6, 12, 18, 24
    ]

    comparison = horizon_metrics.loc[
        horizon_metrics["horizon_hours"].isin(
            selected_horizons
        )
    ].pivot(
        index="horizon_hours",
        columns="model",
        values="mae",
    )

    print(comparison.round(4).to_string())

    print("\n" + "=" * 60)
    print("EVALUATION DES TOTAUX SUR 24 HEURES")
    print("=" * 60)

    daily_metrics = evaluate_predictions(
        daily_totals["actual_total_kwh"],
        daily_totals["predicted_total_kwh"],
    )

    for name, value in daily_metrics.items():

        if value is None:
            print(f"{name.upper()} : N/A")
        else:
            print(f"{name.upper()} : {value:.4f}")

    print("\n" + "=" * 60)
    print("RESUME")
    print("=" * 60)

    print(
        "Fenetres evaluees :",
        predictions["window_id"].nunique(),
    )

    print(
        "Predictions generees :",
        len(predictions),
    )

    print(
        "Observations exclues :",
        len(test_indices) - len(predictions),
    )

    print(
        f"Temps d'evaluation : "
        f"{elapsed:.2f} secondes"
    )

    save_results(
        predictions=predictions,
        horizon_metrics=horizon_metrics,
        global_metrics=global_metrics,
        daily_totals=daily_totals,
        test_observations=len(test_indices),
        elapsed=elapsed,
    )

    print("\nFichiers sauvegardes :")

    for filename in [
        "forecast_predictions.csv",
        "forecast_horizon_metrics.csv",
        "forecast_global_metrics.csv",
        "forecast_daily_totals.csv",
        "forecast_summary.json",
    ]:

        print(MODELS_DIR / filename)

    print(
        "\nEvaluation multi-horizon "
        "terminee avec succes."
    )