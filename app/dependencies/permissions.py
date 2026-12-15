from fastapi import Depends, HTTPException

from app.db.models import User
from app.dependencies.auth import get_current_user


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