from decimal import Decimal

from pydantic import BaseModel, Field


class BookingStatistics(BaseModel):
    total_bookings: int
    confirmed_bookings: int
    cancelled_bookings: int
    confirmed_amount: Decimal = Field(description="Сумма подтверждённых бронирований")


class HotelStatistics(BookingStatistics):
    occupancy_today_percent: float | None = Field(
        description="Загрузка на сегодня в процентах. Если номерной фонд не задан, возвращается null."
    )


class AdminStatistics(BookingStatistics):
    total_users: int
    total_hotels: int
    active_hotels: int
