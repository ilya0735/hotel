from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies.permissions import require_manager, get_managed_hotel
from app.db.connection import get_session
from app.db.models import Hotel
from app.schemas.hotels import HotelResponse, HotelUpdate
from app.services.hotels import update_hotel

router = APIRouter(
    prefix="/management",
    tags=["management"],
    dependencies=[Depends(require_manager)]
)


@router.patch("/hotels/{hotel_id}", response_model=HotelResponse)
def edit_hotel(
    data: HotelUpdate,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    updated_hotel = update_hotel(db, hotel, data)

    if updated_hotel is None:
        raise HTTPException(
            status_code=409,
            detail="Такой отель уже существует"
        )

    return updated_hotel