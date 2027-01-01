from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator

from energicast.config import BUILDING_ID

Consumption = Annotated[float, Field(ge=0, allow_inf_nan=False)]

Temperature = Annotated[float, Field(allow_inf_nan=False)]


def validate_timestamp(value: str) -> str:

    try:
        dt = datetime.fromisoformat(value)

    except ValueError:
        raise ValueError("Format de date invalide")

    if dt.tzinfo is not None:
        raise ValueError("La date doit être sans fuseau horaire")

    if dt.minute != 0 or dt.second != 0 or dt.microsecond != 0:
        raise ValueError("La date doit être alignée à l'heure")

    return value


class PredictRequest(BaseModel):
    building_id: str = BUILDING_ID
    timestamp: str
    temperature: Temperature

    history: list[Consumption] = Field(min_length=168, max_length=168)

    @field_validator("timestamp")
    @classmethod
    def check_timestamp(cls, value):
        return validate_timestamp(value)


class ForecastRequest(BaseModel):
    building_id: str = BUILDING_ID
    start_timestamp: str

    history: list[Consumption] = Field(min_length=168, max_length=168)

    future_temperatures: list[Temperature] = Field(min_length=1, max_length=24)

    horizon: int = Field(ge=1, le=24, strict=True)

    @field_validator("start_timestamp")
    @classmethod
    def check_timestamp(cls, value):
        return validate_timestamp(value)

    @model_validator(mode="after")
    def check_temperatures(self):

        if len(self.future_temperatures) != self.horizon:
            raise ValueError("Le nombre de températures doit correspondre à l'horizon")

        return self


# ==========================================
# 5. VALIDATION DU BATIMENT
# ==========================================
