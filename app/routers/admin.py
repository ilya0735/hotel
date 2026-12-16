from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.dependencies.permissions import require_admin
from app.schemas.common import PositiveId
from app.schemas.hotels import AdminHotelResponse, HotelCreate, HotelResponse, HotelManagerUpdate
from app.services.hotels import create_hotel, assign_manager, delete_hotel, restore_hotel, get_all_hotels
from app.schemas.bookings import AdminBookingResponse
from app.schemas.users import UserResponse, UserRoleUpdate, UserStatusUpdate
from app.services.bookings import get_all_bookings
from app.schemas.statistics import AdminStatistics
from app.services.statistics import get_admin_statistics
from app.services.users import get_all_users, update_user_role, update_user_status
from app.db.models import User

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)]
)


@router.get("/statistics", response_model=AdminStatistics)
def admin_statistics(db: Session = Depends(get_session)):
    return get_admin_statistics(db)


@router.post("/hotels", response_model=HotelResponse, status_code=201)
def add_hotel(
    data: HotelCreate,
    db: Session = Depends(get_session)
):
    hotel = create_hotel(db, data)

    if hotel is None:
        raise HTTPException(
            status_code=409,
            detail="Такой отель уже существует"
        )

    return hotel


@router.patch("/hotels/{hotel_id}/manager",response_model=HotelResponse)
def update_hotel_manager(
    hotel_id: PositiveId,
    data: HotelManagerUpdate,
    db: Session = Depends(get_session)
):
    hotel = assign_manager(db, hotel_id, data)

    if hotel is None:
        raise HTTPException(
            status_code=404,
            detail="Отель или подходящий управляющий не найден"
        )

    return hotel


@router.delete("/hotels/{hotel_id}", response_model=HotelResponse)
def remove_hotel(
    hotel_id: PositiveId,
    db: Session = Depends(get_session)
):
    hotel = delete_hotel(db, hotel_id)

    if hotel is None:
        raise HTTPException(
            status_code=409,
            detail="Невозможно удалить отель"
        )

    return hotel


@router.patch("/hotels/{hotel_id}",response_model=HotelResponse)
def recover_hotel(
    hotel_id: PositiveId,
    db: Session = Depends(get_session)
):
    hotel = restore_hotel(db, hotel_id)

    if hotel is None:
        raise HTTPException(
            status_code=404,
            detail="Удалённый отель не найден"
        )

    return hotel


@router.get("/hotels", response_model=list[AdminHotelResponse])
def list_hotels(
    db: Session = Depends(get_session)
):
    return get_all_hotels(db)


@router.get("/users", response_model=list[UserResponse])
def list_users(
    role: Literal["user", "manager", "admin"] | None = None,
    db: Session = Depends(get_session)
):
    return get_all_users(db, role)


@router.get("/bookings", response_model=list[AdminBookingResponse])
def list_bookings(
    db: Session = Depends(get_session)
):
    return get_all_bookings(db)


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def change_user_role(
    user_id: PositiveId,
    data: UserRoleUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_session)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=403,
            detail="Нельзя изменить собственную роль"
        )

    try:
        user = update_user_role(db, user_id, data)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден"
        )

    return user


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def change_user_status(
    user_id: PositiveId,
    data: UserStatusUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_session)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=403,
            detail="Нельзя изменить собственный статус"
        )

    user = update_user_status(db, user_id, data)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Пользователь не найден"
        )

    return user