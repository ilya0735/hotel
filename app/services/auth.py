from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import User
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import hash_password, verify_password


def register_user(
        db: Session,
        data: UserRegister
) -> User | None:

    query = (
        insert(User)
        .values(
            email=data.email,
            hashed_password=hash_password(data.password),
        )
        .on_conflict_do_nothing(index_elements=[User.email])
        .returning(User)
    )

    user = db.scalar(query)
    db.commit()

    if user is not None:
        db.refresh(user)

    return user


DUMMY_HASH = hash_password("пароль для заглушки")


def authenticate_user(
        db: Session,
        data: UserLogin
) -> User | None:

    user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if user:
        hashed_password = user.hashed_password
    else:
        hashed_password = DUMMY_HASH

    password_ok = verify_password(data.password, hashed_password)

    if user is None or not password_ok or not user.is_active:
        return None

    return user