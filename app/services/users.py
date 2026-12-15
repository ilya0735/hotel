from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User, Hotel
from app.schemas.users import UserRoleUpdate, UserStatusUpdate


def get_all_users(
    db: Session,
    role: str | None = None
) -> list[User]:

    query = select(User).order_by(User.id)

    if role is not None:
        query = query.where(User.role == role)

    return list(db.scalars(query).all())


def update_user_role(
    db: Session,
    user_id: int,
    data: UserRoleUpdate
) -> User | None:

    user = db.get(User, user_id, with_for_update=True)

    if user is None:
        return None

    if user.role == "manager" and data.role != "manager":
        query = (
            select(Hotel.id)
            .where(Hotel.manager_id == user_id)
            .limit(1)
        )

        if db.scalar(query) is not None:
            raise ValueError(
                "За менеджером закреплены отели"
            )

    user.role = data.role
    db.commit()

    return user


def update_user_status(
    db: Session,
    user_id: int,
    data: UserStatusUpdate
) -> User | None:

    user = db.get(User, user_id)

    if user is None:
        return None

    user.is_active = data.is_active
    db.commit()

    return user