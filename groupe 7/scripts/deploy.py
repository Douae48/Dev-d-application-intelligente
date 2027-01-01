"""Déployer ou restaurer une paire d'images GHCR déjà publiée."""

import argparse
import os
import re
import subprocess
from pathlib import Path


def deploy(tag):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+(?:\.[0-9]+)?(?:-rc[0-9]+)?", tag):
        raise ValueError("Tag attendu vX.Y ou vX.Y.Z")
    folder = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    for service in ("backend", "frontend"):
        env[service.upper() + "_IMAGE"] = f"ghcr.io/douae48/energicast-{service}:{tag}"
    for args in [
        ["pull"],
        ["up", "-d", "--no-build", "--wait", "--wait-timeout", "180"],
    ]:
        subprocess.run(["docker", "compose", *args], cwd=folder, env=env, check=True)
    (folder / "runtime").mkdir(exist_ok=True)
    with (folder / "runtime" / "deployments.log").open("a") as log:
        log.write(tag + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    deploy(parser.parse_args().tag)
