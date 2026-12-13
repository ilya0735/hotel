from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas.auth import UserRegister
from app.schemas.users import UserResponse
from app.services.auth import register_user


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    data: UserRegister,
    db: Session = Depends(get_session)
):
    user = register_user(db, data)

    if user is None:
        raise HTTPException(
            status_code=409,
            detail="Пользователь с таким email уже существует"
        )

    return user