import hashlib
import json
import os
import re
from functools import lru_cache

from energicast.config import BUILDING_ID, FEATURE_COLUMNS, MODELS_DIR, ROOT_DIR

RELEASE = os.getenv("ENERGICAST_RELEASE", "initial")
if not re.fullmatch(r"initial|[0-9]+", RELEASE):
    raise ValueError("Version invalide")
DIRECTORY = MODELS_DIR if RELEASE == "initial" else ROOT_DIR / "releases" / RELEASE
ACTIVE = DIRECTORY / "best_model.joblib"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@lru_cache(maxsize=1)
def info():
    meta = {
        "version": "initial",
        "sha256": "29cd9c5ea43ff72e14d6c12d64d02a47d33f6c8e02d8dac3b128a549107f5852",
        "run_id": None,
        "mae": json.loads((MODELS_DIR / "metrics.json").read_text())["test_metrics"][
            "mae"
        ],
    }
    manifest = ROOT_DIR / "runtime" / "local" / "initial.json"
    if RELEASE == "initial" and manifest.exists():
        meta.update(json.loads(manifest.read_text()))
    if RELEASE != "initial":
        meta = json.loads((DIRECTORY / "manifest.json").read_text())
    if digest(ACTIVE) != meta["sha256"] or meta["version"] != RELEASE:
        raise OSError("Artefact incompatible")
    return dict(
        meta,
        building_id=BUILDING_ID,
        features=FEATURE_COLUMNS,
        model="random_forest_tuned",
    )
