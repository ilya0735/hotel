from datetime import date

from fastapi import HTTPException, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import get_token_user_id
from app.db.connection import get_session
from app.db.models import User



def get_nights(check_in: date, check_out: date) -> int:
    if check_in >= check_out:
        raise HTTPException(
            status_code=422,
            detail="Выезд должен быть позже заезда"
        )

    return (check_out - check_in).days



bearer = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_session)
) -> User:

    credentials_exception = HTTPException(
        status_code=401,
        detail="Не удалось подтвердить учётные данные",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise credentials_exception

    user_id = get_token_user_id(credentials.credentials)

    if user_id is None:
        raise credentials_exception

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise credentials_exception

    return user