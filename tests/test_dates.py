from datetime import date, timedelta

import pytest
from fastapi import HTTPException

from app.dependencies.hotels import get_nights


def test_get_nights_success():
    check_in = date.today() + timedelta(days=1)
    check_out = check_in + timedelta(days=5)

    assert get_nights(check_in, check_out) == 5


def test_check_out_before_check_in():
    check_in = date.today() + timedelta(days=3)
    check_out = check_in - timedelta(days=1)

    with pytest.raises(HTTPException) as error:
        get_nights(check_in, check_out)

    assert error.value.status_code == 422
    assert error.value.detail == "Выезд должен быть позже заезда"


def test_same_dates():
    day = date.today() + timedelta(days=1)

    with pytest.raises(HTTPException) as error:
        get_nights(day, day)

    assert error.value.status_code == 422
    assert error.value.detail == "Выезд должен быть позже заезда"


def test_check_in_in_past():
    today = date.today()
    check_in = today - timedelta(days=1)
    check_out = today + timedelta(days=1)

    with pytest.raises(HTTPException) as error:
        get_nights(check_in, check_out)

    assert error.value.status_code == 422
    assert error.value.detail == "Дата заезда не может быть в прошлом"
