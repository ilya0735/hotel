from datetime import date
from decimal import Decimal
from re import fullmatch

from pydantic import BaseModel, Field, ConfigDict, field_validator


class AvailabilityImport(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category_name: str = Field(min_length=1, max_length=100)
    stay_date: date
    quota: int = Field(ge=0, le=2_147_483_647, strict=True)
    price_per_night: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    @field_validator("stay_date", mode="before")
    @classmethod
    def validate_date(cls, value):
        if isinstance(value, date):
            return value

        if isinstance(value, str) and fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value
        ):
            return value

        raise ValueError("Некорректный формат даты")


class AvailabilityProcessedResponse(BaseModel):
    processed: int


class AvailabilityResponse(BaseModel):
    category_id: int
    category_name: str
    stay_date: date
    total_rooms: int
    booked_rooms: int
    quota: int
    price_per_night: Decimal