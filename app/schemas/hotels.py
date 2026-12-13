from decimal import Decimal

from pydantic import BaseModel, Field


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