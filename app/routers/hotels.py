from datetime import date

from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas import HotelSearchResult, RoomCategorySearchResult
from app.services.hotels import find_hotels, find_room_categories

router = APIRouter(prefix="/hotels", tags=["hotels"])


@router.get("/", response_model=list[HotelSearchResult])
def search(
        city: str,
        check_in: date,
        check_out: date,
        db: Session = Depends(get_session),
):
    if check_in >= check_out:
        raise HTTPException(status_code=422, detail="Выезд должен быть позже заезда")

    return find_hotels(db, city, check_in, check_out)


@router.get("/{hotel_id}/room-categories", response_model=list[RoomCategorySearchResult])
def get_room_categories(
        hotel_id: int,
        check_in: date,
        check_out: date,
        db: Session = Depends(get_session)
):
    if check_in >= check_out:
        raise HTTPException(status_code=422, detail="Выезд должен быть позже заезда")

    return find_room_categories(db, hotel_id, check_in, check_out)