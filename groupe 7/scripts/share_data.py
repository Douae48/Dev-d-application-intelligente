"""Transférer exclusivement le snapshot historique DVC via une archive de livraison."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import yaml

root = Path(__file__).resolve().parents[1]
store = root / ".dvc-store" / "files" / "md5"
index = yaml.safe_load((root / "data/snapshot.dvc").read_text())["outs"][0]["md5"]


def key(md5):
    return md5[:2] + "/" + md5[2:]


def verify(data, expected):
    if hashlib.md5(data, usedforsecurity=False).hexdigest() != expected.split(".")[0]:
        raise ValueError("Objet DVC altéré")


def members(raw):
    verify(raw, index)
    entries = json.loads(raw)
    if sorted(i["relpath"] for i in entries) != [
        "energicast_clean.csv",
        "test.csv",
        "train.csv",
        "validation.csv",
    ]:
        raise ValueError("Contenu inattendu")
    return [index] + [i["md5"] for i in entries]


def transfer(path, restore):
    if restore:
        with ZipFile(path) as z:
            for obj in members(z.read(key(index))):
                data = z.read(key(obj))
                verify(data, obj)
                dest = store / key(obj)
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists():
                    verify(dest.read_bytes(), obj)
                else:
                    dest.write_bytes(data)
        subprocess.run(["dvc", "pull", "data/snapshot.dvc"], cwd=root, check=True)
    else:
        with ZipFile(path, "x", compression=ZIP_DEFLATED) as z:
            for obj in members((store / key(index)).read_bytes()):
                data = (store / key(obj)).read_bytes()
                verify(data, obj)
                z.writestr(key(obj), data)
            z.write(root / "NOTICE.md", "NOTICE.md")
    print(index, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--restore", action="store_true")
    args = parser.parse_args()
    transfer(args.archive, args.restore)
