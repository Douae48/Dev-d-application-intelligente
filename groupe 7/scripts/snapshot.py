"""Amorcer le snapshot sans détruire les éventuelles données locales."""

import hashlib
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[1] / "data"
target = root / "snapshot"
target.mkdir(exist_ok=True)
for name in ["train", "test", "validation", "energicast_clean"]:
    path = target / (name + ".csv")
    expected = (root / "processed" / path.name).read_bytes().replace(b"\r\n", b"\n")
    if path.exists():
        if path.read_bytes().replace(b"\r\n", b"\n") != expected:
            raise ValueError(f"{path} différent du CSV fourni")
    else:
        path.write_bytes(expected.replace(b"\n", b"\r\n"))
    print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
print(
    "Référence DVC",
    yaml.safe_load((root / "snapshot.dvc").read_text())["outs"][0]["md5"],
)
