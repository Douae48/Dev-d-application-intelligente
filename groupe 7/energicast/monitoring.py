"""Journal local du bâtiment unique, dates locales alignées à l'heure."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

from energicast.config import PROCESSED_DIR, ROOT_DIR
from energicast.release import info


@contextmanager
def db():
    path = Path(os.getenv("ENERGICAST_DB", ROOT_DIR / "runtime/events.db"))
    path.parent.mkdir(exist_ok=True, parents=True)
    conn = sqlite3.connect(path, timeout=10)
    try:
        with conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS requests(status INTEGER,ms REAL,created DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS predictions(ts TEXT,h INTEGER,kwh REAL,version TEXT,created DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS observations(ts TEXT PRIMARY KEY,electricity_kwh REAL,temperature REAL);
            CREATE INDEX IF NOT EXISTS targets ON predictions(ts,version);
            """)
            yield conn
    finally:
        conn.close()


def request(status, seconds):
    with db() as c:
        c.execute(
            "INSERT INTO requests(status,ms) VALUES (?,?)", (status, seconds * 1000)
        )


def record(req, result):
    version = info()["version"]
    result["version"] = version
    rows = result.get("forecasts", [result])
    with db() as c:
        c.executemany(
            "INSERT INTO predictions(ts,h,kwh,version) VALUES (?,?,?,?)",
            [
                (r["timestamp"], h, r["prediction_kwh"], version)
                for h, r in enumerate(rows, 1)
            ],
        )


def observe(items):
    with db() as c:
        c.executemany("INSERT INTO observations VALUES(?,?,?)", items)


def observations(c):
    return pd.read_sql(
        "select ts as timestamp,electricity_kwh,temperature from observations order by ts",
        c,
        parse_dates=["timestamp"],
    )


def drift(current, reference, limit=1.0):
    if len(current) < 24:
        return {"state": "insufficient", "count": len(current)}

    # Compare like hours, months and day types to avoid calendar mix effects.
    def keys(frame):
        d = frame.timestamp.dt
        return [d.month, d.hour, d.day_of_week >= 5]

    cols = ["temperature", "electricity_kwh"]
    groups = reference.groupby(keys(reference))[cols]
    idx = pd.MultiIndex.from_arrays(keys(current))
    expected = groups.mean().reindex(idx).to_numpy()
    if not np.isfinite(expected).all():
        return {"state": "no_reference"}
    residual = reference[cols] - groups.transform("mean")
    delta = np.abs((current[cols].to_numpy() - expected).mean(axis=0))
    scores = dict(
        zip(
            cols,
            (delta / residual.std(ddof=0).clip(lower=1e-6).to_numpy()).tolist(),
            strict=True,
        )
    )
    return {
        "state": "alert" if max(scores.values()) > limit else "ok",
        "scores": scores,
        "limit": limit,
        "count": len(current),
    }


def report():
    version = info()["version"]
    with db() as c:
        total, errors, invalid = c.execute(
            "select count(*),count(case when status>=400 then 1 end),count(case when status=422 then 1 end) from requests"
        ).fetchone()
        latency = [
            row[0]
            for row in c.execute(
                "select ms from requests order by rowid desc limit 1000"
            )
        ]
        actual = observations(c).tail(168)
        count = c.execute(
            "select count(*) from predictions where version=?", (version,)
        ).fetchone()[0]
        # One latest pre-observation prediction per target and horizon.
        matched = pd.read_sql(
            """select o.ts,p.h,p.kwh,o.electricity_kwh from observations o join predictions p
        on o.ts=p.ts where p.version=?
        and datetime(p.created,'localtime') < datetime(o.ts)
        and p.rowid=(select max(q.rowid) from predictions q where q.ts=p.ts and q.h=p.h and q.version=p.version and datetime(q.created,'localtime')<datetime(o.ts)) order by o.ts desc limit 4032""",
            c,
            params=(version,),
        )
    ref = pd.read_csv(PROCESSED_DIR / "train.csv", parse_dates=["timestamp"])
    change = drift(actual, ref)
    alerts = []
    if change["state"] == "alert":
        alerts.append(
            "Dérive : vérifier compteur, météo et occupation avant réentraînement."
        )
    if errors:
        alerts.append("Erreurs HTTP enregistrées, consulter les journaux.")
    if (
        len(actual) > 1
        and actual.timestamp.diff().dropna().ne(pd.Timedelta(hours=1)).any()
    ):
        alerts.append("Trous dans les relevés horaires.")
    if len(actual) >= 24 and actual.electricity_kwh.tail(24).nunique() == 1:
        alerts.append("Compteur constant sur 24 relevés.")
    scores = {}
    for h, frame in matched.groupby("h"):
        e = (frame.kwh - frame.electricity_kwh).head(168)
        scores[str(h)] = {
            "n": len(e),
            "mae": float(e.abs().mean()),
            "rmse": float(np.sqrt((e**2).mean())),
        }
        if h == 1 and len(e) >= 24 and scores[str(h)]["mae"] > info()["mae"] * 1.5:
            alerts.append("Dégradation de la MAE à une heure.")
    return {
        "version": version,
        "requests": total,
        "errors": errors,
        "invalid": invalid,
        "latency_ms_p50_p95": np.percentile(latency, [50, 95]).tolist()
        if latency
        else [],
        "predictions": count,
        "observations": len(actual),
        "drift": change,
        "performance": scores,
        "recent_pairs": matched.loc[matched["h"] == 1]
        .head(168)
        .iloc[::-1]
        .to_dict("records"),
        "alerts": alerts,
    }


if __name__ == "__main__":
    ref = pd.read_csv(PROCESSED_DIR / "train.csv", parse_dates=["timestamp"])
    demo = ref.tail(168).copy()
    demo["electricity_kwh"] += 200
    print("SIMULATION isolée +200 kWh", drift(demo, ref))
