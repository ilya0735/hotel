from datetime import date

from fastapi import Depends, APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.schemas.hotels import HotelSearchResult, RoomCategorySearchResult, HotelResponse, HotelCreate, \
    HotelManagerUpdate
from app.services.hotels import find_hotels, find_room_categories, create_hotel, assign_manager
from app.dependencies.hotels import get_nights
from app.dependencies.permissions import require_admin

router = APIRouter(prefix="/hotels", tags=["hotels"])


@router.get("/", response_model=list[HotelSearchResult])
def search(
        city: str,
        check_in: date,
        check_out: date,
        db: Session = Depends(get_session),
        nights: int = Depends(get_nights),
):

    return find_hotels(db, city, check_in, check_out, nights)


@router.get("/{hotel_id}/room-categories", response_model=list[RoomCategorySearchResult])
def get_room_categories(
        hotel_id: int,
        check_in: date,
        check_out: date,
        db: Session = Depends(get_session),
        nights: int = Depends(get_nights)
):

    return find_room_categories(db, hotel_id, check_in, check_out, nights)


@router.post(
    "/",
    response_model=HotelResponse,
    status_code=201,
    dependencies=[Depends(require_admin)]
)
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


@router.patch(
    "/{hotel_id}/manager",
    response_model=HotelResponse,
    dependencies=[Depends(require_admin)]
)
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