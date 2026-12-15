from datetime import date

from fastapi import Depends, APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.db.connection import get_session
from app.schemas.hotels import HotelSearchResult, RoomCategorySearchResult
from app.services.hotels import find_hotels, find_room_categories
from app.dependencies.hotels import get_nights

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


