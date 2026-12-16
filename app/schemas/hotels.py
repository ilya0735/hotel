from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class HotelSearchResult(BaseModel):
    id: int
    name: str
    stars: int = Field(ge=1, le=5)
    price_from: Decimal
    avg_price_per_night: Decimal


class RoomCategorySearchResult(BaseModel):
    id: int
    name: str
    capacity: int
    total_price: Decimal
    avg_price_per_night: Decimal


class HotelCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    city: str = Field(min_length=1, max_length=100)
    stars: int = Field(ge=1, le=5)


class HotelManagerUpdate(BaseModel):
    manager_id: int = Field(gt=0)


class HotelPublic(BaseModel):
    id: int
    name: str
    city: str
    stars: int


class HotelResponse(HotelPublic):
    manager_id: int | None
    is_active: bool


class HotelUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=100)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    stars: int | None = Field(default=None, ge=1, le=5)