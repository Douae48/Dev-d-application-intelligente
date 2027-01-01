import os
from secrets import compare_digest

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify(value, variable):
    expected = os.getenv(variable)
    if not expected:
        raise HTTPException(503, "Clé du service non configurée")
    if not value or not compare_digest(value.encode(), expected.encode()):
        raise HTTPException(401, "Clé absente ou invalide")


def authenticated(value: str | None = Security(header)):
    verify(value, "ENERGICAST_API_KEY")


def administrator(value: str | None = Security(header)):
    verify(value, "ENERGICAST_ADMIN_KEY")
