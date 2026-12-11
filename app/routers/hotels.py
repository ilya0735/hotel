from datetime import date

from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Hotel, RoomCategory, Availability
from app.database import get_session
from app.schemas import HotelSearchResult, RoomCategorySearchResult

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

    nights = (check_out - check_in).days

    category_prices = (
        select(
            RoomCategory.hotel_id,
            RoomCategory.id.label("category_id"),
            func.sum(Availability.price_per_night).label("total_price"),
        )
        .select_from(RoomCategory)
        .join(Availability, Availability.category_id == RoomCategory.id)
        .where(
            Availability.stay_date >= check_in,
            Availability.stay_date < check_out,
            Availability.quota > 0,
        )
        .group_by(RoomCategory.hotel_id, RoomCategory.id)
        .having(func.count() == nights)
        .cte("category_prices")
    )

    price_from = func.min(category_prices.c.total_price).label("price_from")

    query = (
        select(Hotel.id, Hotel.name, Hotel.stars, price_from, func.round(price_from/nights, 2).label("avg_price_per_night"))
        .select_from(Hotel)
        .join(category_prices, category_prices.c.hotel_id == Hotel.id)
        .where(Hotel.city == city)
        .group_by(Hotel.id, Hotel.name)
        .order_by(price_from, Hotel.id)
    )

    return db.execute(query).mappings().all()


@router.get("/{hotel_id}/room-categories", response_model=list[RoomCategorySearchResult])
def get_room_categories(
        hotel_id: int,
        check_in: date,
        check_out: date,
        db: Session = Depends(get_session)
):
    if check_in >= check_out:
        raise HTTPException(status_code=422, detail="Выезд должен быть позже заезда")

    nights = (check_out - check_in).days

    total_price = func.sum(Availability.price_per_night).label("total_price")

    query = (
        select(
            RoomCategory.id.label("id"),
            RoomCategory.name,
            RoomCategory.capacity,
            total_price,
            func.round(total_price / nights, 2).label("avg_price_per_night"),
        )
        .select_from(RoomCategory)
        .join(Availability, Availability.category_id == RoomCategory.id)
        .where(
            RoomCategory.hotel_id == hotel_id,
            Availability.stay_date >= check_in,
            Availability.stay_date < check_out,
            Availability.quota > 0,
        )
        .group_by(RoomCategory.id, RoomCategory.name, RoomCategory.capacity)
        .having(func.count() == nights)
        .order_by(total_price, RoomCategory.id)
    )

    return db.execute(query).mappings().all()




