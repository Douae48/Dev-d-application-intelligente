"""Tracking local par défaut. Le serveur HTTP peut être choisi via MLFLOW_TRACKING_URI."""

import os
import subprocess
import tempfile
from pathlib import Path

import joblib
import mlflow
from mlflow import MlflowClient

from energicast.config import FEATURE_COLUMNS, PROCESSED_DIR, ROOT_DIR
from energicast.release import digest

NAME = "EnergiCast-Hog-office-Bill"
STORE = ROOT_DIR / "runtime"
STORE.mkdir(exist_ok=True)


def setup():
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    mlflow.set_tracking_uri(
        os.environ.get(
            "MLFLOW_TRACKING_URI", "sqlite:///" + (STORE / "mlflow.db").as_posix()
        )
    )
    mlflow.set_experiment(NAME)


def track(name, model, scores, x, files=(), register=False, tags=None):
    setup()
    with (
        mlflow.start_run(run_name=name) as run,
        tempfile.TemporaryDirectory() as folder,
    ):
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        mlflow.set_tags(
            {
                "commit": commit,
                "code_dirty": str(
                    bool(
                        subprocess.check_output(
                            ["git", "status", "--porcelain", "--", "."]
                        )
                    )
                ),
                "selection": "mae",
                "features": ",".join(FEATURE_COLUMNS),
                **(tags or {}),
            }
        )
        mlflow.log_params({k: str(v)[:500] for k, v in model.get_params().items()})
        mlflow.log_metrics({k: float(v) for k, v in scores.items() if v is not None})
        for file in files:
            mlflow.log_param("sha256_" + file.name, digest(file))
        for path in (ROOT_DIR / "data").glob("*.dvc"):
            mlflow.log_artifact(str(path), "data")
        for source in (ROOT_DIR / "energicast").glob("*.py"):
            mlflow.log_artifact(str(source), "code")
        mlflow.log_artifact(str(ROOT_DIR / "requirements-ml.txt"))
        artifact = Path(folder) / "best_model.joblib"
        if tags and tags.get("purpose") == "import":
            from energicast.config import MODEL_PATH, MODELS_DIR

            artifact = MODEL_PATH
            for filename in (
                "metrics.json",
                "forecast_summary.json",
                "candidate_ranking.csv",
            ):
                mlflow.log_artifact(str(MODELS_DIR / filename), "evaluation")
        else:
            joblib.dump(model, artifact)
        mlflow.log_artifact(str(artifact), "artifacts")
        mlflow.set_tag("sha256", digest(artifact))
        saved = mlflow.sklearn.log_model(
            model,
            name="model",
            input_example=x.iloc[:2],
            serialization_format="cloudpickle",
            pip_requirements=(ROOT_DIR / "requirements-inference.txt")
            .read_text()
            .splitlines()
            + ["cloudpickle==3.1.3"]
            + (["xgboost==3.2.0"] if name.startswith("xgboost") else []),
        )
        if register:
            version = mlflow.register_model(saved.model_uri, NAME)
            alias = (
                "initial" if tags and tags.get("purpose") == "import" else "candidate"
            )
            MlflowClient().set_registered_model_alias(NAME, alias, version.version)
            print("Candidate", version.version, run.info.run_id)
            return version.version
        return run.info.run_id


def training(name, model, train, validation, x):
    track(
        name,
        model,
        {
            **{"train_" + k: v for k, v in train.items()},
            **{"val_" + k: v for k, v in validation.items()},
        },
        x,
        [PROCESSED_DIR / "train.csv", PROCESSED_DIR / "validation.csv"],
    )


if __name__ == "__main__":
    import pandas as pd
    from sklearn.base import clone

    from energicast.config import TARGET_COLUMN
    from energicast.metrics import evaluate_predictions
    from energicast.predict import load_model
    from energicast.train import get_models

    paths = [
        ROOT_DIR / "data/snapshot" / (s + ".csv")
        for s in ["train", "validation", "test"]
    ]
    train, val, test = map(pd.read_csv, paths)
    models = get_models()
    models["random_forest_tuned"] = clone(load_model())
    ranking = {}
    for label, est in models.items():
        est.fit(train[FEATURE_COLUMNS], train[TARGET_COLUMN])
        metrics = evaluate_predictions(
            val[TARGET_COLUMN], est.predict(val[FEATURE_COLUMNS]).clip(min=0)
        )
        ranking[label] = metrics["mae"]
        print(label, metrics, flush=True)
        track(
            label,
            est,
            {"val_" + k: v for k, v in metrics.items()},
            train[FEATURE_COLUMNS],
            paths[:2],
        )
    full = pd.concat([train, val])
    winner = min(ranking, key=ranking.get)
    candidate = clone(models[winner]).fit(full[FEATURE_COLUMNS], full[TARGET_COLUMN])
    metrics = evaluate_predictions(
        test[TARGET_COLUMN], candidate.predict(test[FEATURE_COLUMNS])
    )
    track(
        winner + "_refit",
        candidate,
        metrics,
        full[FEATURE_COLUMNS],
        paths,
        register=True,
        tags={
            "purpose": "reproduction",
            "selected": winner,
            "validation_mae": str(ranking[winner]),
        },
    )
