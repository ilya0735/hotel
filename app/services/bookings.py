from datetime import datetime, UTC

from sqlalchemy import select, Sequence
from sqlalchemy.orm import Session

from app.db.models import Booking, RoomCategory, Availability
from app.schemas.bookings import BookingCreate



def book_room(
    db: Session,
    data: BookingCreate,
    user_id: int,
    nights: int
) -> Booking | None:

    category = db.get(RoomCategory, data.category_id)

    if category is None:
        return None

    if data.guests > category.capacity:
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


def get_user_bookings(
    db: Session,
    user_id: int
) -> Sequence[Booking]:

    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.created_at.desc(), Booking.id.desc())
    )

    return db.scalars(query).all()


def get_user_booking(
    db: Session,
    booking_id: int,
    user_id: int
) -> Booking | None:

    query = (
        select(Booking)
        .where(
            Booking.id == booking_id,
            Booking.user_id == user_id
        )
    )

    return db.scalar(query)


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
            Booking.status == "confirmed"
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