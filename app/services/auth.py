from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import UserRegister
from app.security import hash_password


def register_user(db: Session, data: UserRegister) -> User | None:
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
