import pandas as pd
import pytest

from energicast.config import BUILDING_ID, SITE_ID
from energicast.monitoring import db, report
from energicast.prepare import clean
from energicast.release import info


def test_clean():
    times = pd.date_range("2020-01-01", periods=3, freq="h")
    energy = pd.DataFrame({"timestamp": times, BUILDING_ID: [1.0, 2.0, 3.0]})
    weather = pd.DataFrame(
        {"timestamp": times, "site_id": SITE_ID, "airTemperature": [10.0, None, 40.0]}
    )
    assert clean(energy, weather).temperature.tolist() == [10.0, 10.0, 40.0]
    with pytest.raises(ValueError):
        clean(energy, weather.iloc[1:])


def test_errors_only_before_target():
    version = info()["version"]
    with db() as c:
        for t in pd.date_range("2020-01-01", periods=24, freq="h"):
            c.execute("insert into observations values(?,?,?)", (t.isoformat(), 240, 5))
            for v, k, when in [
                (version, 200, "2019-12-01"),
                ("other", 235, "2019-12-01"),
                (version, 239, "2020-02-01"),
            ]:
                c.execute(
                    "insert into predictions values(?,?,?,?,?)",
                    (t.isoformat(), 1, k, v, when),
                )
    out = report()
    assert len(out["recent_pairs"]) == 24
    assert out["recent_pairs"][0]["kwh"] == 200
    assert out["performance"]["1"] == {"n": 24, "mae": 40, "rmse": 40}
    assert any("MAE" in item for item in out["alerts"])


def test_real_hour_validation():
    from backend.extra import Reading

    for timestamp in ("2099-01-01T00:00:00", "2022-01-01T00:01:00"):
        with pytest.raises(ValueError):
            Reading(timestamp=timestamp, electricity_kwh=2, temperature=1)
