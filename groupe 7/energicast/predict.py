from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from energicast.config import (
    BUILDING_ID,
    CLEAN_DATA_PATH,
    FEATURE_COLUMNS,
    LAGS,
    MIN_HISTORY_HOURS,
    MODEL_PATH,
    ROLLING_WINDOWS,
    TARGET_COLUMN,
    TEMPERATURE_COLUMN,
    TIMESTAMP_COLUMN,
)


@lru_cache(maxsize=1)
def load_model():
    """Charge et conserve le modele final en memoire."""

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Modele introuvable : {MODEL_PATH}"
        )

    from energicast.release import ACTIVE, info
    info()
    model = joblib.load(ACTIVE)

    if not hasattr(model, "predict"):
        raise TypeError(
            "Le modele charge ne possede pas "
            "de methode predict."
        )

    if hasattr(model, "n_features_in_") and model.n_features_in_ != len(FEATURE_COLUMNS):
            raise ValueError(
                "Nombre de features incompatible."
            )

    if hasattr(model, "feature_names_in_") and list(model.feature_names_in_) != FEATURE_COLUMNS:
            raise ValueError(
                "Ordre des features incompatible."
            )

    return model


def validate_prediction_inputs(
    history,
    timestamp,
    temperature,
):
    """Valide les donnees necessaires a la prediction."""

    history = np.asarray(
        history,
        dtype=float,
    )

    if history.ndim != 1:
        raise ValueError(
            "L'historique doit etre unidimensionnel."
        )

    if len(history) < MIN_HISTORY_HOURS:
        raise ValueError(
            f"Au moins {MIN_HISTORY_HOURS} "
            "consommations historiques sont necessaires."
        )

    if not np.isfinite(history).all():
        raise ValueError(
            "L'historique contient des valeurs non finies."
        )

    if (history < 0).any():
        raise ValueError(
            "Les consommations ne peuvent pas etre negatives."
        )

    timestamp = pd.Timestamp(timestamp)

    if pd.isna(timestamp):
        raise ValueError(
            "Timestamp invalide."
        )

    if timestamp.tzinfo is not None:
        raise ValueError(
            "Le timestamp doit utiliser la meme "
            "convention horaire que le dataset."
        )

    if timestamp != timestamp.floor("h"):
        raise ValueError(
            "Le timestamp doit correspondre "
            "a une heure exacte."
        )

    temperature = float(temperature)

    if not np.isfinite(temperature):
        raise ValueError(
            "Temperature invalide."
        )

    return history, timestamp, temperature


def build_prediction_features(
    history,
    timestamp,
    temperature,
):
    """Construit les features utilisees pendant l'entrainement."""

    history, timestamp, temperature = (
        validate_prediction_inputs(
            history,
            timestamp,
            temperature,
        )
    )

    hour = timestamp.hour
    day_of_week = timestamp.day_of_week
    month = timestamp.month

    features = {
        TEMPERATURE_COLUMN: temperature,

        "hour": hour,
        "day_of_week": day_of_week,
        "month": month,
        "is_weekend": int(day_of_week >= 5),

        "hour_sin": np.sin(
            2 * np.pi * hour / 24
        ),

        "hour_cos": np.cos(
            2 * np.pi * hour / 24
        ),

        "day_sin": np.sin(
            2 * np.pi * day_of_week / 7
        ),

        "day_cos": np.cos(
            2 * np.pi * day_of_week / 7
        ),

        "month_sin": np.sin(
            2 * np.pi * (month - 1) / 12
        ),

        "month_cos": np.cos(
            2 * np.pi * (month - 1) / 12
        ),
    }

    # Consommations precedentes

    for lag in LAGS:

        features[f"lag_{lag}"] = float(
            history[-lag]
        )

    # Statistiques glissantes

    for window in ROLLING_WINDOWS:

        values = history[-window:]

        features[f"rolling_mean_{window}"] = float(
            np.mean(values)
        )

        features[f"rolling_std_{window}"] = float(
            np.std(values, ddof=1)
        )

    X = pd.DataFrame(
        [features],
        columns=FEATURE_COLUMNS,
    )

    if X.isna().any().any():
        raise ValueError(
            "Les features contiennent des valeurs manquantes."
        )

    if not np.isfinite(
        X.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Les features contiennent des valeurs non finies."
        )

    return X


def predict_one_hour(
    history,
    timestamp,
    temperature,
    model=None,
):
    """Predit la consommation electrique de l'heure cible."""

    X = build_prediction_features(
        history=history,
        timestamp=timestamp,
        temperature=temperature,
    )

    if model is None:
        model = load_model()

    prediction = float(
        model.predict(X)[0]
    )

    if not np.isfinite(prediction):
        raise ValueError(
            "La prediction obtenue est invalide."
        )

    if prediction < 0:
        raise ValueError(
            "La prediction obtenue est negative."
        )

    return {
        "building_id": BUILDING_ID,
        "timestamp": pd.Timestamp(
            timestamp
        ).isoformat(),
        "prediction_kwh": prediction,
        "horizon_hours": 1,
        "model": "random_forest_tuned",
    }


if __name__ == "__main__":

    print("=" * 60)
    print("ENERGICAST - PREDICTION A UNE HEURE")
    print("=" * 60)

    df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    df = df.sort_values(
        TIMESTAMP_COLUMN
    ).reset_index(drop=True)

    # Derniere observation du dataset

    target_row = df.iloc[-1]

    target_timestamp = target_row[
        TIMESTAMP_COLUMN
    ]

    target_temperature = float(
        target_row[TEMPERATURE_COLUMN]
    )

    actual_consumption = float(
        target_row[TARGET_COLUMN]
    )

    # Historique disponible avant l'heure cible

    history_df = df.iloc[
        -(MIN_HISTORY_HOURS + 1):-1
    ]

    history = history_df[
        TARGET_COLUMN
    ].to_numpy()

    expected_timestamps = pd.date_range(
        end=target_timestamp - pd.Timedelta(hours=1),
        periods=MIN_HISTORY_HOURS,
        freq="h",
    )

    assert pd.DatetimeIndex(
        history_df[TIMESTAMP_COLUMN]
    ).equals(expected_timestamps), (
        "Historique horaire non continu."
    )

    print("\nChargement du modele...")

    model = load_model()

    print("Modele charge avec succes.")

    print("\nDonnees d'entree :")

    print("Batiment :", BUILDING_ID)

    print(
        "Timestamp cible :",
        target_timestamp,
    )

    print(
        "Temperature :",
        target_temperature,
        "C",
    )

    print(
        "Historique disponible :",
        len(history),
        "heures",
    )

    print(
        "Derniere consommation connue :",
        history[-1],
        "kWh",
    )

    X = build_prediction_features(
        history=history,
        timestamp=target_timestamp,
        temperature=target_temperature,
    )

    print("\nDimensions des features :", X.shape)

    print("\nFeatures generees :")

    print(
        X.T.to_string(
            header=False
        )
    )

    result = predict_one_hour(
        history=history,
        timestamp=target_timestamp,
        temperature=target_temperature,
        model=model,
    )

    prediction = result["prediction_kwh"]

    absolute_error = abs(
        actual_consumption - prediction
    )

    print("\n" + "=" * 60)
    print("RESULTAT DE LA PREDICTION")
    print("=" * 60)

    print(
        f"Consommation reelle : "
        f"{actual_consumption:.4f} kWh"
    )

    print(
        f"Consommation predite : "
        f"{prediction:.4f} kWh"
    )

    print(
        f"Erreur absolue : "
        f"{absolute_error:.4f} kWh"
    )

    # Comparaison avec la prediction deja sauvegardee

    predictions_path = (
        MODEL_PATH.parent / "test_predictions.csv"
    )

    saved_predictions = pd.read_csv(
        predictions_path,
        parse_dates=[TIMESTAMP_COLUMN],
    )

    reference = saved_predictions.loc[
        saved_predictions[TIMESTAMP_COLUMN]
        == target_timestamp,
        "prediction",
    ]

    if len(reference) != 1:
        raise ValueError(
            "Prediction de reference introuvable "
            "ou dupliquee."
        )

    reference_prediction = float(
        reference.iloc[0]
    )

    assert np.isclose(
        prediction,
        reference_prediction,
        rtol=1e-8,
        atol=1e-6,
    ), "La prediction differe du resultat de reference."

    print(
        f"\nPrediction de reference : "
        f"{reference_prediction:.4f} kWh"
    )

    print("Coherence avec l'evaluation finale : OK")

    print("\nReponse structuree :")
    print(result)

    print("\nPrediction terminee avec succes.")