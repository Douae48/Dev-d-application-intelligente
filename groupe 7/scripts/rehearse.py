"""Replay isolé. Aucune observation, promotion ou écriture dans le registre de service."""

import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
(root / "runtime").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=root / "runtime", prefix="simulation-") as tmp:
    base = Path(tmp)
    for name in ["energicast", "backend", "models", "data/processed"]:
        shutil.copytree(
            root / name,
            base / name,
            ignore=shutil.ignore_patterns("__pycache__", "candidates"),
        )
    for name in ["requirements-ml.txt", "requirements-inference.txt"]:
        shutil.copy2(root / name, base / name)
    env = dict(
        os.environ,
        PYTHONUTF8="1",
        PYTHONPATH=str(base),
        ENERGICAST_RELEASE="initial",
        ENERGICAST_API_KEY=secrets.token_hex(),
        ENERGICAST_ADMIN_KEY=secrets.token_hex(),
        ENERGICAST_DB=str(base / "simulation.db"),
        DVC_NO_ANALYTICS="1",
        MLFLOW_TRACKING_URI="sqlite:///" + (base / "simulation.db.mlflow").as_posix(),
        MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR="false",
        MLFLOW_DISABLE_AGENT_HINT="1",
    )

    def run(*args):
        subprocess.run(args, env=env, cwd=base, check=True)

    run("dvc", "init", "--no-scm")
    run("dvc", "remote", "add", "-d", "simulation", "local-storage")
    run(
        sys.executable,
        "-c",
        """
import os
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from backend.main import app
from energicast.monitoring import report
from energicast.retrain import train,export,acceptable
from energicast.tracking import MlflowClient,NAME
t=pd.date_range('2021-01-01',periods=24*42,freq='h')
rows=[dict(timestamp=d.isoformat(),temperature=float(12+7*np.sin(i/73)),electricity_kwh=float(670+42*np.sin(i/13)+15*np.sin(i/5))) for i,d in enumerate(t)]
with TestClient(app) as api:
    reply=api.post('/v1/observations',json=rows,headers={'X-API-Key':os.environ['ENERGICAST_ADMIN_KEY']})
    assert reply.status_code==200,reply.text[:200]
    assert reply.json()["drift"]["state"]=="alert"
assert report()['drift']['state']=='alert'
print('SIMULATION drift',report()['drift'],flush=True)
train()
client=MlflowClient()
v=client.get_model_version_by_alias(NAME,'candidate')
scores=client.get_run(v.run_id).data.metrics
assert acceptable(scores),scores
assert not acceptable(dict(scores,mae=scores['current_mae']+1))
export(int(v.version))
assert str(v.version)=='1'
print('SIMULATION candidate approved',scores,flush=True)
""",
    )
    for release in ["1", "initial"]:
        env["ENERGICAST_RELEASE"] = release
        run(
            sys.executable,
            "-c",
            """
import os
from fastapi.testclient import TestClient
from backend.main import app
with TestClient(app,headers={'X-API-Key':os.environ['ENERGICAST_API_KEY']}) as api:
    assert api.get('/health').status_code==200
    meta=api.get('/v1/model/info').json()
    assert meta['version']==os.environ['ENERGICAST_RELEASE']
    p=api.post('/v1/predict',json=dict(timestamp='2021-03-01T00:00:00',temperature=10,history=[670]*168)).json()
    assert p['version']==meta['version']
    print('SIMULATION service',p['version'],p['prediction_kwh'],flush=True)
""",
        )
    print("SIMULATION OK : retour au modèle initial")
