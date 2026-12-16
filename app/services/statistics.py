from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.models import Booking, Hotel, RoomCategory, User
from app.schemas.statistics import AdminStatistics, HotelStatistics
from app.services.availability import get_availability


def _booking_totals() -> Select:
    confirmed = Booking.status == "confirmed"
    return select(
        func.count(Booking.id).label("total_bookings"),
        func.count(Booking.id).filter(confirmed).label("confirmed_bookings"),
        func.count(Booking.id).filter(Booking.status == "cancelled").label("cancelled_bookings"),
        func.coalesce(func.sum(Booking.total_price).filter(confirmed), 0).label("confirmed_amount")
    )


def get_hotel_statistics(db: Session, hotel_id: int) -> HotelStatistics:
    query = (
        _booking_totals()
        .join(RoomCategory, RoomCategory.id == Booking.category_id)
        .where(RoomCategory.hotel_id == hotel_id)
    )
    totals = db.execute(query).mappings().one()

    today = date.today()
    rooms = get_availability(db, hotel_id, today, today)
    booked = sum(row["booked_rooms"] for row in rooms)
    total = sum(row["total_rooms"] for row in rooms)

    return HotelStatistics(
        **totals,
        occupancy_today_percent=round(100 * booked / total, 2) if total else None
    )


def get_admin_statistics(db: Session) -> AdminStatistics:
    query = _booking_totals().add_columns(
        select(func.count(User.id)).scalar_subquery().label("total_users"),
        select(func.count(Hotel.id)).scalar_subquery().label("total_hotels"),
        select(func.count(Hotel.id))
        .where(Hotel.is_active.is_(True))
        .scalar_subquery()
        .label("active_hotels")
    )
    return AdminStatistics.model_validate(db.execute(query).mappings().one())
