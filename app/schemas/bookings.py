from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BookingCreate(BaseModel):
    category_id: int = Field(gt=0)
    check_in: date
    check_out: date
    guests: int = Field(gt=0)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    category_id: int
    check_in: date
    check_out: date
    guests: int
    total_price: Decimal
    status: str
    created_at: datetime
    cancelled_at: datetime | None


class ManagementBookingResponse(BookingResponse):
    category_name: str


class UserBookingResponse(ManagementBookingResponse):
    hotel_id: int
    hotel_name: str