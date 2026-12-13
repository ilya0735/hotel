from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import UserRegister
from app.security import hash_password


def register_user(db: Session, data: UserRegister) -> User | None:
    existing_user = db.scalar(
        select(User).where(User.email == data.email)
    )

    if existing_user:
        return None

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user

