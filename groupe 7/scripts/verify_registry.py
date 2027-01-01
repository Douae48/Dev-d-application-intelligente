"""Contrôle du registre et de l'artefact initial réellement servi."""

from pathlib import Path
from tempfile import TemporaryDirectory

from energicast.release import digest, info
from energicast.tracking import NAME, MlflowClient, setup

setup()
client = MlflowClient()
version = client.get_model_version_by_alias(NAME, "initial")
run = client.get_run(version.run_id)
assert run.info.status == "FINISHED"
assert run.data.tags["sha256"] == info()["sha256"]
with TemporaryDirectory() as tmp:
    path = Path(
        client.download_artifacts(version.run_id, "artifacts/best_model.joblib", tmp)
    )
    assert digest(path) == info()["sha256"]
print("OK", version.version, version.run_id, run.data.metrics)
