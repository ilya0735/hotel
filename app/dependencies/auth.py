from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.db.models import User


def get_current_user(
    request: Request,
    db: Session = Depends(get_session)
) -> User:

    credentials_exception = HTTPException(
        status_code=401,
        detail="Не удалось подтвердить учётные данные"
    )

    user_id = request.session.get("user_id")

    if user_id is None:
        raise credentials_exception

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise credentials_exception

    return user