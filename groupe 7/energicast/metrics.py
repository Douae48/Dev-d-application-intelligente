
"""
Metriques d'evaluation du projet EnergiCast.

Auteur : Kouchih Douae
Groupe : 7
Responsabilite : Data & Machine Learning
"""

import numpy as np

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


def evaluate_predictions(
    y_true,
    y_pred,
) -> dict:
    """Calcule les metriques de regression."""

    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)

    if y_true.ndim != 1 or y_pred.ndim != 1:
        raise ValueError(
            "Les valeurs doivent etre unidimensionnelles."
        )

    if len(y_true) != len(y_pred):
        raise ValueError(
            "Les dimensions des predictions sont incorrectes."
        )

    if len(y_true) < 2:
        raise ValueError(
            "Au moins deux observations sont necessaires."
        )

    if not np.isfinite(y_true).all():
        raise ValueError(
            "Valeurs reelles non finies."
        )

    if not np.isfinite(y_pred).all():
        raise ValueError(
            "Predictions non finies."
        )

    mae = mean_absolute_error(
        y_true,
        y_pred,
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_true,
            y_pred,
        )
    )

    r2 = r2_score(
        y_true,
        y_pred,
    )

    # Evite une division par zero dans le MAPE.
    nonzero_mask = y_true != 0

    if nonzero_mask.any():

        mape = np.mean(
            np.abs(
                (
                    y_true[nonzero_mask]
                    - y_pred[nonzero_mask]
                )
                / y_true[nonzero_mask]
            )
        ) * 100

        mape = float(mape)

    else:

        mape = None

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "mape": mape,
    }


if __name__ == "__main__":

    y_true = [100, 200, 300]

    y_pred = [110, 190, 310]

    metrics = evaluate_predictions(
        y_true,
        y_pred,
    )

    print("Verification des metriques :")

    for name, value in metrics.items():

        if value is None:
            print(f"{name.upper()} : N/A")
        else:
            print(f"{name.upper()} : {value:.4f}")
