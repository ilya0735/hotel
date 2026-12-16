from collections.abc import Sequence
from datetime import datetime, UTC, date

from sqlalchemy import select, RowMapping, Select
from sqlalchemy.orm import Session

from app.db.models import Booking, RoomCategory, Availability, Hotel, User
from app.schemas.bookings import BookingCreate


def book_room(
    db: Session,
    data: BookingCreate,
    user_id: int,
    nights: int
) -> Booking | None:

    query = (
        select(RoomCategory)
        .join(Hotel)
        .where(
            RoomCategory.id == data.category_id,
            Hotel.is_active.is_(True),
            RoomCategory.capacity >= data.guests
        )
        .with_for_update(read=True)
    )

    category = db.scalar(query)

    if category is None:
        return None

    query = (
        select(Availability)
        .where(
            Availability.category_id == data.category_id,
            Availability.stay_date >= data.check_in,
            Availability.stay_date < data.check_out,
            Availability.quota > 0
        )
        .order_by(Availability.stay_date)
        .with_for_update()
    )

    availability = db.scalars(query).all()

    if len(availability) != nights:
        db.rollback()
        return None

    total_price = sum(
        item.price_per_night for item in availability
    )

    for item in availability:
        item.quota -= 1

    booking = Booking(
        user_id=user_id,
        category_id=data.category_id,
        check_in=data.check_in,
        check_out=data.check_out,
        guests=data.guests,
        total_price=total_price
    )

    db.add(booking)
    db.commit()
    db.refresh(booking)

    return booking


def cancel_booking(
    db: Session,
    booking_id: int,
    user_id: int
) -> Booking | None:

    query = (
        select(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id,
            Booking.status == "confirmed",
            Booking.check_in > date.today()
        )
        .with_for_update()
    )

    booking = db.scalar(query)

    if booking is None:
        return None

    query = (
        select(Availability)
        .where(
            Availability.category_id == booking.category_id,
            Availability.stay_date >= booking.check_in,
            Availability.stay_date < booking.check_out
        )
        .order_by(Availability.stay_date)
        .with_for_update()
    )

    availability = db.scalars(query).all()

    nights = (booking.check_out - booking.check_in).days

    if len(availability) != nights:
        db.rollback()
        return None

    for item in availability:
        item.quota += 1

    booking.status = "cancelled"
    booking.cancelled_at = datetime.now(UTC)

    db.commit()
    db.refresh(booking)

    return booking


def _bookings_with_category() -> Select:
    return (
        select(
            Booking.id,
            Booking.user_id,
            Booking.category_id,
            RoomCategory.name.label("category_name"),
            Booking.check_in,
            Booking.check_out,
            Booking.guests,
            Booking.total_price,
            Booking.status,
            Booking.created_at,
            Booking.cancelled_at
        )
        .join(RoomCategory, RoomCategory.id == Booking.category_id)
    )


def _bookings_with_hotel() -> Select:
    return (
        _bookings_with_category()
        .add_columns(
            Hotel.id.label("hotel_id"),
            Hotel.name.label("hotel_name"),
            Hotel.city
        )
        .join(Hotel, Hotel.id == RoomCategory.hotel_id)
    )


def get_hotel_bookings(
    db: Session,
    hotel_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    status: str | None = None
) -> Sequence[RowMapping]:
    query = (
        _bookings_with_category()
        .add_columns(User.email.label("user_email"))
        .join(User, User.id == Booking.user_id)
        .where(RoomCategory.hotel_id == hotel_id)
        .order_by(Booking.created_at.desc(), Booking.id.desc())
    )

    if date_from is not None:
        query = query.where(Booking.check_out > date_from)

    if date_to is not None:
        query = query.where(Booking.check_in <= date_to)

    if category_id is not None:
        query = query.where(Booking.category_id == category_id)

    if status is not None:
        query = query.where(Booking.status == status)

    return db.execute(query).mappings().all()


def get_all_bookings(db: Session) -> Sequence[RowMapping]:
    query = (
        _bookings_with_hotel()
        .add_columns(User.email.label("user_email"))
        .join(User, User.id == Booking.user_id)
        .order_by(Booking.id.desc())
    )

    return db.execute(query).mappings().all()


def _user_bookings_query(user_id: int) -> Select:
    return _bookings_with_hotel().where(Booking.user_id == user_id)


def get_user_bookings(
    db: Session,
    user_id: int
) -> Sequence[RowMapping]:

    query = _user_bookings_query(user_id).order_by(
        Booking.created_at.desc(),
        Booking.id.desc()
    )

    return db.execute(query).mappings().all()


def get_user_booking(
    db: Session,
    booking_id: int,
    user_id: int
) -> RowMapping | None:

    query = _user_bookings_query(user_id).where(
        Booking.id == booking_id
    )

    return db.execute(query).mappings().one_or_none()