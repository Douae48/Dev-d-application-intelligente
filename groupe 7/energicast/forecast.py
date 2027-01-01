import numpy as np
import pandas as pd

from energicast.config import (
    BUILDING_ID,
    CLEAN_DATA_PATH,
    MAX_FORECAST_HORIZON,
    MIN_HISTORY_HOURS,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    TIMESTAMP_COLUMN,
)
from energicast.metrics import evaluate_predictions
from energicast.predict import (
    load_model,
    predict_one_hour,
    validate_prediction_inputs,
)


def forecast_recursive(
    history,
    start_timestamp,
    future_temperatures,
    horizon=24,
    model=None,
):
    """
    Genere une prevision recursive de 1 a 24 heures.

    history :
        Consommations horaires precedant la premiere
        heure cible, de la plus ancienne a la plus recente.

    start_timestamp :
        Timestamp de la premiere heure a predire.

    future_temperatures :
        Temperatures prevues pour chaque heure cible.

    horizon :
        Nombre d'heures a predire.
    """

    if (
        isinstance(horizon, bool)
        or not isinstance(horizon, (int, np.integer))
    ):
        raise ValueError(  # noqa: TRY004 - contrat de validation de la prevision
            "L'horizon doit etre un entier."
        )

    if not 1 <= horizon <= MAX_FORECAST_HORIZON:
        raise ValueError(
            f"L'horizon doit etre compris entre "
            f"1 et {MAX_FORECAST_HORIZON} heures."
        )

    temperatures = np.asarray(
        future_temperatures,
        dtype=float,
    )

    if temperatures.ndim != 1:
        raise ValueError(
            "Les temperatures doivent etre "
            "unidimensionnelles."
        )

    if len(temperatures) != horizon:
        raise ValueError(
            "Le nombre de temperatures doit "
            "correspondre a l'horizon."
        )

    if not np.isfinite(temperatures).all():
        raise ValueError(
            "Les temperatures contiennent "
            "des valeurs non finies."
        )

    history, start_timestamp, _ = (
        validate_prediction_inputs(
            history=history,
            timestamp=start_timestamp,
            temperature=temperatures[0],
        )
    )

    # Copie pour ne pas modifier l'historique original

    rolling_history = history[
        -MIN_HISTORY_HOURS:
    ].tolist()

    if model is None:
        model = load_model()

    forecasts = []

    for step in range(horizon):

        target_timestamp = (
            start_timestamp
            + pd.Timedelta(hours=step)
        )

        result = predict_one_hour(
            history=rolling_history,
            timestamp=target_timestamp,
            temperature=temperatures[step],
            model=model,
        )

        prediction = result["prediction_kwh"]

        forecasts.append({
            "timestamp": target_timestamp.isoformat(),
            "horizon_hours": step + 1,
            "temperature": float(temperatures[step]),
            "prediction_kwh": prediction,
        })

        # La prediction devient une consommation
        # historique pour l'heure suivante

        rolling_history.append(prediction)

        # Conservation des 168 dernieres heures

        rolling_history = rolling_history[
            -MIN_HISTORY_HOURS:
        ]

    predictions = [
        item["prediction_kwh"]
        for item in forecasts
    ]

    return {
        "building_id": BUILDING_ID,
        "model": "random_forest_tuned",
        "strategy": "recursive",
        "start_timestamp": start_timestamp.isoformat(),
        "end_timestamp": forecasts[-1]["timestamp"],
        "horizon_hours": int(horizon),
        "total_prediction_kwh": float(
            np.sum(predictions)
        ),
        "average_prediction_kwh": float(
            np.mean(predictions)
        ),
        "min_prediction_kwh": float(
            np.min(predictions)
        ),
        "max_prediction_kwh": float(
            np.max(predictions)
        ),
        "forecasts": forecasts,
    }


if __name__ == "__main__":

    print("=" * 60)
    print("ENERGICAST - PREVISION RECURSIVE")
    print("=" * 60)

    df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    df = df.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    horizon = 24

    # Dernieres 24 heures du dataset

    future_df = df.iloc[
        -horizon:
    ].copy()

    # Historique strictement anterieur

    history_df = df.iloc[
        -(MIN_HISTORY_HOURS + horizon):-horizon
    ].copy()

    history = history_df[
        TARGET_COLUMN
    ].to_numpy()

    start_timestamp = future_df.iloc[0][
        TIMESTAMP_COLUMN
    ]

    future_temperatures = future_df[
        TEMPERATURE_COLUMN
    ].to_numpy()

    actual_consumptions = future_df[
        TARGET_COLUMN
    ].to_numpy()

    expected_history = pd.date_range(
        end=start_timestamp - pd.Timedelta(hours=1),
        periods=MIN_HISTORY_HOURS,
        freq="h",
    )

    expected_future = pd.date_range(
        start=start_timestamp,
        periods=horizon,
        freq="h",
    )

    assert pd.DatetimeIndex(
        history_df[TIMESTAMP_COLUMN]
    ).equals(expected_history), (
        "Historique horaire non continu."
    )

    assert pd.DatetimeIndex(
        future_df[TIMESTAMP_COLUMN]
    ).equals(expected_future), (
        "Periode future non continue."
    )

    print("\nDonnees d'entree :")

    print("Batiment :", BUILDING_ID)
    print("Historique :", len(history), "heures")
    print("Horizon :", horizon, "heures")
    print("Debut :", start_timestamp)

    print(
        "Fin :",
        future_df[TIMESTAMP_COLUMN].max(),
    )

    print(
        "Temperatures disponibles :",
        len(future_temperatures),
    )

    print("\nChargement du modele...")

    model = load_model()

    result = forecast_recursive(
        history=history,
        start_timestamp=start_timestamp,
        future_temperatures=future_temperatures,
        horizon=horizon,
        model=model,
    )

    forecast_df = pd.DataFrame(
        result["forecasts"]
    )

    forecast_df["actual_kwh"] = (
        actual_consumptions
    )

    forecast_df["absolute_error"] = np.abs(
        forecast_df["actual_kwh"]
        - forecast_df["prediction_kwh"]
    )

    print("\n" + "=" * 60)
    print("PREVISIONS HORAIRES")
    print("=" * 60)

    print(
        forecast_df.round(4).to_string(
            index=False
        )
    )

    print("\n" + "=" * 60)
    print("RESUME DE LA PREVISION")
    print("=" * 60)

    print(
        f"Consommation totale reelle : "
        f"{actual_consumptions.sum():.4f} kWh"
    )

    print(
        f"Consommation totale predite : "
        f"{result['total_prediction_kwh']:.4f} kWh"
    )

    print(
        f"Consommation moyenne predite : "
        f"{result['average_prediction_kwh']:.4f} kWh"
    )

    print(
        f"Consommation minimale predite : "
        f"{result['min_prediction_kwh']:.4f} kWh"
    )

    print(
        f"Consommation maximale predite : "
        f"{result['max_prediction_kwh']:.4f} kWh"
    )

    metrics = evaluate_predictions(
        actual_consumptions,
        forecast_df["prediction_kwh"].to_numpy(),
    )

    print("\nMetriques sur cette journee :")

    for name, value in metrics.items():

        if value is None:
            print(f"{name.upper()} : N/A")
        else:
            print(
                f"{name.upper()} : {value:.4f}"
            )

    # Verification de la premiere prediction

    first_prediction = predict_one_hour(
        history=history,
        timestamp=start_timestamp,
        temperature=future_temperatures[0],
        model=model,
    )

    assert np.isclose(
        forecast_df.iloc[0]["prediction_kwh"],
        first_prediction["prediction_kwh"],
        rtol=1e-8,
        atol=1e-6,
    ), "Premiere prediction incoherente."

    assert len(forecast_df) == horizon

    assert np.isfinite(
        forecast_df["prediction_kwh"]
    ).all()

    assert (
        forecast_df["prediction_kwh"] >= 0
    ).all()

    print("\nNombre de predictions : OK")
    print("Validite des predictions : OK")
    print("Coherence de la premiere prediction : OK")

    print("\nPrevision recursive terminee avec succes.")