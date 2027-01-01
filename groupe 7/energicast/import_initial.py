"""Enregistrer l'artefact historique tel quel, sans inventer son run d'entraînement."""

import json
import os

import numpy as np
import pandas as pd

from energicast.config import FEATURE_COLUMNS, PROCESSED_DIR, TARGET_COLUMN
from energicast.metrics import evaluate_predictions
from energicast.predict import load_model
from energicast.release import RELEASE, info
from energicast.tracking import NAME, STORE, MlflowClient, track


def main():
    if RELEASE != "initial":
        raise ValueError("Sélectionner le modèle initial")
    model = load_model()
    paths = [PROCESSED_DIR / (s + ".csv") for s in ["train", "validation", "test"]]
    test = pd.read_csv(paths[-1])
    x = test[FEATURE_COLUMNS]
    scores = evaluate_predictions(test[TARGET_COLUMN], model.predict(x))
    if not np.isclose(scores["mae"], info()["mae"]):
        raise ValueError("Artefact différent du rapport")
    version = track(
        "import_initial",
        model,
        scores,
        x,
        paths,
        register=True,
        tags={"purpose": "import"},
    )
    run = MlflowClient().get_model_version(NAME, str(version)).run_id
    meta = {
        "run_id": run,
        "registry_version": str(version),
        "purpose": "import",
        "dataset": MlflowClient().get_run(run).data.params["sha256_train.csv"],
    }
    output = STORE / (
        "docker" if os.getenv("MLFLOW_TRACKING_URI", "").startswith("http") else "local"
    )
    output.mkdir(exist_ok=True)
    (output / "initial.json").write_text(json.dumps(meta))
    print(meta, scores)


if __name__ == "__main__":
    main()
