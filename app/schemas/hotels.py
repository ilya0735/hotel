from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator

from app.schemas.common import City, PositiveId


class HotelSearchResult(BaseModel):
    id: int
    name: str
    city: str
    stars: int = Field(ge=1, le=5)
    price_from: Decimal
    avg_price_per_night: Decimal


class RoomCategorySearchResult(BaseModel):
    id: int
    name: str
    capacity: int
    available_rooms: int
    total_price: Decimal
    avg_price_per_night: Decimal


class HotelCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    city: City
    stars: int = Field(ge=1, le=5, strict=True)


class HotelManagerUpdate(BaseModel):
    manager_id: PositiveId = Field(strict=True)


class HotelPublic(BaseModel):
    id: int
    name: str
    city: str
    stars: int


class HotelResponse(HotelPublic):
    manager_id: int | None
    is_active: bool


class AdminHotelResponse(HotelResponse):
    manager_email: EmailStr | None


class HotelUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str | None = Field(default=None, min_length=1, max_length=100)
    city: City | None = None
    stars: int | None = Field(default=None, ge=1, le=5, strict=True)

    @model_validator(mode="after")
    def validate_update(self):
        data = self.model_dump(exclude_unset=True)

        if not data:
            raise ValueError("Укажите хотя бы одно поле")

        if None in data.values():
            raise ValueError("Поля не могут быть null")

        return self