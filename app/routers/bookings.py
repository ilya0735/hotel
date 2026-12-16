from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.db.models import User
from app.dependencies.auth import get_current_user
from app.dependencies.hotels import get_nights
from app.schemas.common import PositiveId
from app.schemas.bookings import BookingCreate, BookingResponse, UserBookingResponse
from app.services.bookings import (
    book_room,
    get_user_bookings,
    get_user_booking,
    cancel_booking,
)


router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=201)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    nights = get_nights(data.check_in, data.check_out)

    booking = book_room(db, data, current_user.id, nights)

    if booking is None:
        raise HTTPException(
            status_code=409,
            detail="Невозможно создать бронирование"
        )

    return booking


@router.get("", response_model=list[UserBookingResponse])
def get_bookings(
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return get_user_bookings(db, current_user.id)


@router.get("/{booking_id}", response_model=UserBookingResponse)
def get_booking(
    booking_id: PositiveId,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    booking = get_user_booking(
        db, booking_id, current_user.id
    )

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Бронирование не найдено"
        )

    return booking


@router.patch("/{booking_id}", response_model=BookingResponse)
def cancel(
    booking_id: PositiveId,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    booking = cancel_booking(db, booking_id, current_user.id)

    if booking is None:
        raise HTTPException(
            status_code=409,
            detail="Невозможно отменить бронирование"
        )

    return booking