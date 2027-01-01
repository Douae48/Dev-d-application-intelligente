"""Validation hors ligne puis export d'une version explicitement approuvée."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone

from energicast.config import FEATURE_COLUMNS as FEATURES
from energicast.config import ROOT_DIR, TARGET_COLUMN
from energicast.features import build_features
from energicast.metrics import evaluate_predictions
from energicast.monitoring import db, observations
from energicast.predict import load_model
from energicast.release import digest, info


def acceptable(scores):
    return all(np.isfinite(v) for v in scores.values()) and (
        scores["mae"] <= scores["current_mae"]
        and scores["mae"] <= 0.9 * scores["daily_mae"]
        and scores["recursive_mae"] <= scores["current_recursive_mae"]
    )


def recursive(model, frame):
    # Small single-row calls are faster without joblib worker creation.
    from copy import copy

    from energicast.predict import build_prediction_features

    model = copy(model).set_params(n_jobs=1)
    errors = []
    for start in range(len(frame) - 168, len(frame), 24):
        history = frame.iloc[start - 168 : start].electricity_kwh.tolist()
        for row in frame.iloc[start : start + 24].itertuples():
            x = build_prediction_features(
                history[-168:], row.timestamp, row.temperature
            )
            pred = max(0.0, float(model.predict(x)[0]))
            errors.append(abs(pred - row.electricity_kwh))
            history.append(pred)
    return float(np.mean(errors))


def prepare(rows):
    if len(rows) < 672 or rows.timestamp.min() <= pd.Timestamp("2017-12-31 23:00"):
        raise ValueError(
            "Au moins 672 heures nouvelles et consécutives après 2017 requises"
        )
    if (rows.timestamp.dt.floor("h") != rows.timestamp).any():
        raise ValueError("Heures entières requises")
    frame = rows.assign(temperature_imputed=0)
    return build_features(frame)


def train():
    from energicast.tracking import track

    with db() as c:
        rows = observations(c)
    frame = prepare(rows)
    if rows.electricity_kwh.nunique() < 2:
        raise ValueError("Vérifier le compteur constant")
    path = ROOT_DIR / "data" / "recent.csv"
    rows.to_csv(path, index=False)
    for args in [["add", "data/recent.csv"], ["push", "data/recent.csv.dvc"]]:
        subprocess.run(["dvc", *args], cwd=ROOT_DIR, check=True)
    a, b = frame.iloc[:-168], frame.tail(168)
    if b.timestamp.min().isoformat() <= info().get("test_end", "2017-12-31T23:00:00"):
        raise ValueError("Réserver une nouvelle semaine de test")
    current = load_model()
    candidate = clone(current).fit(a[FEATURES], a[TARGET_COLUMN])
    x = b[FEATURES]
    y = b[TARGET_COLUMN]
    scores = evaluate_predictions(y, candidate.predict(x))
    scores.update(
        current_mae=float(np.abs(y - current.predict(x)).mean()),
        daily_mae=float(np.abs(y - b.lag_24).mean()),
        recursive_mae=recursive(candidate, rows),
        current_recursive_mae=recursive(current, rows),
    )
    track(
        "recent",
        candidate,
        scores,
        a[FEATURES],
        [path],
        register=True,
        tags={
            "purpose": "retrain",
            "parent": info()["sha256"],
            "test_end": b.timestamp.iloc[-1].isoformat(),
            "eligible": str(acceptable(scores)),
        },
    )
    print(scores, "Éligible", acceptable(scores))


def export(version):
    from energicast.tracking import NAME, MlflowClient, setup

    setup()
    client = MlflowClient()
    registered = client.get_model_version(NAME, str(version))
    data = client.get_run(registered.run_id).data
    tags = data.tags
    if (
        client.get_run(registered.run_id).info.status != "FINISHED"
        or tags.get("purpose") != "retrain"
        or tags["parent"] != info()["sha256"]
        or not acceptable(data.metrics)
    ):
        raise ValueError(
            "Promotion refusée : comparaison absente, obsolète ou défavorable"
        )
    target = ROOT_DIR / "releases" / str(version)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(
            client.download_artifacts(
                registered.run_id, "artifacts/best_model.joblib", temp
            )
        )
        if digest(path) != tags["sha256"]:
            raise ValueError("Empreinte invalide")
        model = joblib.load(path)
        if list(model.feature_names_in_) != FEATURES:
            raise ValueError("Variables incompatibles")
        target.mkdir(parents=True)
        (target / "best_model.joblib").write_bytes(path.read_bytes())
    meta = dict(
        version=str(version),
        run_id=registered.run_id,
        sha256=tags["sha256"],
        mae=data.metrics["mae"],
        commit=tags["commit"],
        test_end=tags["test_end"],
        dataset=data.params["sha256_recent.csv"],
    )
    (target / "manifest.json").write_text(json.dumps(meta))
    client.set_registered_model_alias(NAME, "approved", str(version))
    print(
        "Version approuvée. Configurer ENERGICAST_RELEASE puis recréer le backend.",
        version,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approve", type=int)
    args = parser.parse_args()
    if args.approve is None:
        train()
    else:
        export(args.approve)
