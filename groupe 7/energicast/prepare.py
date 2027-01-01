"""Reconstituer le jeu nettoyé depuis BDG2, sans écraser les références."""

from pathlib import Path

import pandas as pd

from energicast.config import BUILDING_ID, CLEAN_DATA_PATH, RAW_DIR, ROOT_DIR, SITE_ID
from energicast.data import load_data, validate_data
from energicast.features import build_features
from energicast.split import chronological_split


def clean(electricity, weather):
    energy = electricity[["timestamp", BUILDING_ID]].rename(
        columns={BUILDING_ID: "electricity_kwh"}
    )
    temps = weather.loc[
        weather.site_id == SITE_ID, ["timestamp", "airTemperature"]
    ].rename(columns={"airTemperature": "temperature"})
    df = energy.merge(temps, on="timestamp", how="left", validate="one_to_one")
    df["timestamp"] = pd.to_datetime(df.timestamp)
    df = df.sort_values("timestamp").reset_index(drop=True)
    df["temperature_imputed"] = df.temperature.isna().astype(int)
    df["temperature"] = df.temperature.ffill(limit=3)
    validate_data(df)
    return df


def rebuild(raw: Path | None = None):
    if raw is None:
        df = load_data(CLEAN_DATA_PATH)
    else:
        df = clean(
            pd.read_csv(raw / "electricity.csv", usecols=["timestamp", BUILDING_ID]),
            pd.read_csv(
                raw / "weather.csv", usecols=["timestamp", "site_id", "airTemperature"]
            ),
        )
    directory = ROOT_DIR / "runtime" / "prepared"
    directory.mkdir(exist_ok=True, parents=True)
    df.to_csv(directory / "energicast_clean.csv", index=False)
    parts = chronological_split(build_features(df))
    for name, frame in zip(["train", "validation", "test"], parts, strict=True):
        frame.to_csv(directory / (name + ".csv"), index=False)
        print(name, len(frame))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", action="store_true")
    rebuild(RAW_DIR if parser.parse_args().raw else None)
