from datetime import date

from fastapi import HTTPException


def get_nights(check_in: date, check_out: date) -> int:
    if check_in < date.today():
        raise HTTPException(
            status_code=422,
            detail="Дата заезда не может быть в прошлом"
        )

    if check_in >= check_out:
        raise HTTPException(
            status_code=422,
            detail="Выезд должен быть позже заезда"
        )

    return (check_out - check_in).days