from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.dependencies.permissions import require_admin
from app.schemas.hotels import HotelCreate, HotelResponse, HotelManagerUpdate
from app.services.hotels import create_hotel, assign_manager


router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)]
)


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


@router.patch("/{hotel_id}/manager",response_model=HotelResponse)
def update_hotel_manager(
    hotel_id: int,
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