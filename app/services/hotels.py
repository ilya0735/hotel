from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select, RowMapping, Select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Availability, Hotel, RoomCategory, User
from app.schemas.hotels import HotelCreate, HotelManagerUpdate


def _available_category_prices(
        check_in: date,
        check_out: date,
        nights: int
) -> Select:

    return (
        select(
            RoomCategory.hotel_id,
            RoomCategory.id.label("category_id"),
            RoomCategory.name,
            RoomCategory.capacity,
            func.sum(Availability.price_per_night).label("total_price"),
        )
        .join(Availability, Availability.category_id == RoomCategory.id)
        .where(
            Availability.stay_date >= check_in,
            Availability.stay_date < check_out,
            Availability.quota > 0,
        )
        .group_by(
            RoomCategory.hotel_id,
            RoomCategory.id,
            RoomCategory.name,
            RoomCategory.capacity,
        )
        .having(func.count() == nights)
    )


def find_hotels(
        db: Session,
        city: str,
        check_in: date,
        check_out: date,
        nights: int
) -> Sequence[RowMapping]:

    prices = _available_category_prices(check_in, check_out, nights).cte("category_prices")
    price_from = func.min(prices.c.total_price)

    query = (
        select(
            Hotel.id,
            Hotel.name,
            Hotel.stars,
            price_from.label("price_from"),
            func.round(price_from / nights, 2).label("avg_price_per_night"),
        )
        .join(prices, prices.c.hotel_id == Hotel.id)
        .where(Hotel.city == city)
        .group_by(Hotel.id, Hotel.name, Hotel.stars)
        .order_by(price_from, Hotel.id)
    )
    return db.execute(query).mappings().all()


def find_room_categories(
        db: Session,
        hotel_id: int,
        check_in: date,
        check_out: date,
        nights: int
) -> Sequence[RowMapping]:

    prices = (
        _available_category_prices(check_in, check_out, nights)
        .where(RoomCategory.hotel_id == hotel_id)
        .cte("category_prices")
    )

    query = (
        select(
            prices.c.category_id.label("id"),
            prices.c.name,
            prices.c.capacity,
            prices.c.total_price,
            func.round(prices.c.total_price / nights, 2).label("avg_price_per_night"),
        )
        .order_by(prices.c.total_price, prices.c.category_id)
    )
    return db.execute(query).mappings().all()


def create_hotel(db: Session, data: HotelCreate) -> Hotel | None:
    query = (
        insert(Hotel)
        .values(
            name=data.name,
            city=data.city,
            stars=data.stars
        )
        .on_conflict_do_nothing(
            index_elements=[Hotel.name, Hotel.city]
        )
        .returning(Hotel)
    )

    hotel = db.scalar(query)
    db.commit()

    if hotel is not None:
        db.refresh(hotel)

    return hotel


def assign_manager(
    db: Session,
    hotel_id: int,
    data: HotelManagerUpdate
) -> Hotel | None:

    hotel = db.get(Hotel, hotel_id)

    if hotel is None:
        return None

    manager = db.get(User, data.manager_id)

    if manager is None or manager.role != "manager" or not manager.is_active:
        return None

    hotel.manager_id = manager.id

    db.commit()
    db.refresh(hotel)

    return hotel