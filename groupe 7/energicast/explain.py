"""Décomposition exacte par chemin, pour les forêts de régression."""

import numpy as np

from energicast.config import FEATURE_COLUMNS
from energicast.predict import build_prediction_features, load_model


def explain(history, timestamp, temperature):
    model = load_model()
    x = build_prediction_features(history, timestamp, temperature)
    delta = np.zeros(len(FEATURE_COLUMNS))
    base = 0.0
    values = x.to_numpy(dtype=np.float32)[0]
    for tree in model.estimators_:
        t = tree.tree_
        node = 0
        base += t.value[0, 0, 0]
        while t.children_left[node] != -1:
            j = t.feature[node]
            child = (
                t.children_left[node]
                if values[j] <= t.threshold[node]
                else t.children_right[node]
            )
            delta[j] += t.value[child, 0, 0] - t.value[node, 0, 0]
            node = child
    n = len(model.estimators_)
    pred = float(model.predict(x)[0])
    if not np.isclose((base + delta.sum()) / n, pred):
        raise ValueError("Décomposition incohérente")
    return {
        "prediction_kwh": pred,
        "base_kwh": base / n,
        "contributions_kwh": {
            FEATURE_COLUMNS[i]: float(delta[i] / n) for i in np.argsort(-np.abs(delta))
        },
    }


if __name__ == "__main__":
    import pandas as pd
    from sklearn.inspection import permutation_importance

    from energicast.config import PROCESSED_DIR, ROOT_DIR

    df = pd.read_csv(PROCESSED_DIR / "test.csv")
    result = permutation_importance(
        load_model(),
        df[FEATURE_COLUMNS],
        df.electricity_kwh,
        scoring="neg_mean_absolute_error",
        n_repeats=3,
        random_state=42,
        max_samples=512,
    )
    out = ROOT_DIR / "runtime"
    out.mkdir(exist_ok=True)
    pd.DataFrame(
        {
            "variable": FEATURE_COLUMNS,
            "delta_mae": result.importances_mean,
            "std": result.importances_std,
        }
    ).sort_values("delta_mae", ascending=False).to_csv(
        out / "permutation.csv", index=False
    )
