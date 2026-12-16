from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.schemas.bookings import BookingCreate
from app.schemas.hotels import HotelCreate, HotelUpdate


def test_invalid_hotel_stars():
    with pytest.raises(ValidationError) as error:
        HotelCreate(name="Север", city="Москва", stars=6)

    assert error.value.error_count() == 1
    assert error.value.errors()[0]["loc"] == ("stars",)
    assert error.value.errors()[0]["type"] == "less_than_equal"


def test_empty_hotel_update():
    with pytest.raises(ValidationError, match="Укажите хотя бы одно поле"):
        HotelUpdate()


def test_invalid_booking_guests():
    check_in = date.today() + timedelta(days=1)

    with pytest.raises(ValidationError) as error:
        BookingCreate(
            category_id=1,
            check_in=check_in,
            check_out=check_in + timedelta(days=2),
            guests=0
        )

    assert error.value.error_count() == 1
    assert error.value.errors()[0]["loc"] == ("guests",)
    assert error.value.errors()[0]["type"] == "greater_than_equal"
