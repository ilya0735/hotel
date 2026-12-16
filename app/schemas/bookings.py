from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import GuestCount, PositiveId


class BookingCreate(BaseModel):
    category_id: PositiveId = Field(strict=True)
    check_in: date
    check_out: date
    guests: GuestCount = Field(strict=True)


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