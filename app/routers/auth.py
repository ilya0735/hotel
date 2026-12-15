from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.schemas.auth import UserRegister, TokenResponse, UserLogin
from app.schemas.users import UserResponse
from app.services.auth import register_user, authenticate_user
from app.core.security import create_access_token
from app.db.models import User
from app.dependencies.auth import get_current_user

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


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_session)
):
    user = authenticate_user(db, data)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return TokenResponse(
        access_token=create_access_token(user.id),
        token_type="bearer"
    )


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user