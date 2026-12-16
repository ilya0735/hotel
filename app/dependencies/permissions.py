from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import User, Hotel
from app.schemas.common import PositiveId
from app.dependencies.auth import get_current_user
from app.db.connection import get_session


def require_manager(
    current_user: User = Depends(get_current_user)
) -> User:
    if current_user.role not in ("admin", "manager"):
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав"
        )

    return current_user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав"
        )

    return current_user


def get_managed_hotel(
    hotel_id: PositiveId,
    db: Session = Depends(get_session),
    current_user: User = Depends(require_manager)
) -> Hotel:

    hotel = db.get(Hotel, hotel_id)

    if hotel is None or not hotel.is_active:
        raise HTTPException(
            status_code=404,
            detail="Отель не найден или отключён"
        )

    if current_user.role != "admin" and hotel.manager_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Нет прав на управление этим отелем"
        )

    return hotel