import pytest


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("ENERGICAST_DB", str(tmp_path / "events.db"))
    monkeypatch.setenv("ENERGICAST_API_KEY", "test-client")
    monkeypatch.setenv("ENERGICAST_ADMIN_KEY", "test-admin")
