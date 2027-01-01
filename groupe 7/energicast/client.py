import os

import httpx


class Client:
    def __init__(self, base=None, key=None):
        self.base = (
            base or os.getenv("ENERGICAST_API_URL", "http://127.0.0.1:8000")
        ).rstrip("/")
        self.key = key or os.environ["ENERGICAST_API_KEY"]

    def call(self, path, payload=None, **params):
        response = httpx.request(
            "POST" if payload is not None else "GET",
            self.base + "/v1/" + path,
            params=params,
            json=payload,
            headers={"X-API-Key": self.key},
            timeout=45,
            trust_env=False,
        )
        response.raise_for_status()
        return response.json()
