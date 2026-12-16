from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select, RowMapping, Select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Availability, Hotel, RoomCategory, User, Booking
from app.schemas.hotels import HotelCreate, HotelManagerUpdate, HotelUpdate


def _available_category_prices(
        check_in: date,
        check_out: date,
        nights: int,
        guests: int
) -> Select:

    return (
        select(
            RoomCategory.hotel_id,
            RoomCategory.id.label("category_id"),
            RoomCategory.name,
            RoomCategory.capacity,
            func.min(Availability.quota).label("available_rooms"),
            func.sum(Availability.price_per_night).label("total_price"),
        )
        .join(Availability, Availability.category_id == RoomCategory.id)
        .where(
            Availability.stay_date >= check_in,
            Availability.stay_date < check_out,
            Availability.quota > 0,
            RoomCategory.capacity >= guests,
        )
        .group_by(
            RoomCategory.hotel_id,
            RoomCategory.id,
            RoomCategory.name,
            RoomCategory.capacity,
        )
        .having(func.count() == nights)
    )


def get_hotel_cities(db: Session, search: str | None = None) -> list[str]:
    query = (
        select(Hotel.city)
        .where(Hotel.is_active.is_(True))
        .distinct()
        .order_by(Hotel.city)
    )
    prefix = search.casefold() if search else ""
    return [city for city in db.scalars(query) if city.casefold().startswith(prefix)]


def find_hotels(
        db: Session,
        city: str,
        check_in: date,
        check_out: date,
        nights: int,
        guests: int
) -> Sequence[RowMapping]:

    prices = _available_category_prices(check_in, check_out, nights, guests).cte("category_prices")
    price_from = func.min(prices.c.total_price)

    query = (
        select(
            Hotel.id,
            Hotel.name,
            Hotel.city,
            Hotel.stars,
            price_from.label("price_from"),
            func.round(price_from / nights, 2).label("avg_price_per_night"),
        )
        .join(prices, prices.c.hotel_id == Hotel.id)
        .where(
            Hotel.city == city,
            Hotel.is_active.is_(True)
        )
        .group_by(Hotel.id, Hotel.name, Hotel.city, Hotel.stars)
        .order_by(price_from, Hotel.id)
    )
    return db.execute(query).mappings().all()


def find_room_categories(
        db: Session,
        hotel_id: int,
        check_in: date,
        check_out: date,
        nights: int,
        guests: int
) -> Sequence[RowMapping]:

    prices = (
        _available_category_prices(check_in, check_out, nights, guests)
        .join(Hotel, Hotel.id == RoomCategory.hotel_id)
        .where(
            RoomCategory.hotel_id == hotel_id,
            Hotel.is_active.is_(True)
        )
        .cte("category_prices")
    )

    query = (
        select(
            prices.c.category_id.label("id"),
            prices.c.name,
            prices.c.capacity,
            prices.c.available_rooms,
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

    manager = db.get(User, data.manager_id, with_for_update=True)

    if manager is None or manager.role != "manager" or not manager.is_active:
        return None

    hotel.manager_id = manager.id

    db.commit()
    db.refresh(hotel)

    return hotel


def get_hotel(db: Session, hotel_id: int) -> Hotel | None:
    query = (
        select(Hotel)
        .where(
            Hotel.id == hotel_id,
            Hotel.is_active.is_(True)
        )
    )

    return db.scalar(query)


def update_hotel(
    db: Session,
    hotel: Hotel,
    data: HotelUpdate
) -> Hotel | None:

    if data.name is not None:
        hotel.name = data.name

    if data.city is not None:
        hotel.city = data.city

    if data.stars is not None:
        hotel.stars = data.stars

    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        if exc.orig.diag.constraint_name == "uq_hotel_name_city":
            return None

        raise

    db.refresh(hotel)

    return hotel


def delete_hotel(db: Session, hotel_id: int) -> Hotel | None:
    hotel = db.get(Hotel, hotel_id, with_for_update=True)

    if hotel is None or not hotel.is_active:
        return None

    query = (
        select(Booking.id)
        .join(RoomCategory, Booking.category_id == RoomCategory.id)
        .where(
            RoomCategory.hotel_id == hotel_id,
            Booking.status == "confirmed",
            Booking.check_out > date.today()
        )
        .limit(1)
    )

    active_booking = db.scalar(query)

    if active_booking is not None:
        db.rollback()
        return None

    hotel.is_active = False
    db.commit()
    db.refresh(hotel)

    return hotel


def restore_hotel(db: Session, hotel_id: int) -> Hotel | None:
    hotel = db.get(Hotel, hotel_id)

    if hotel is None or hotel.is_active:
        return None

    hotel.is_active = True

    db.commit()
    db.refresh(hotel)

    return hotel


def get_all_hotels(db: Session) -> Sequence[RowMapping]:
    query = (
        select(
            Hotel.id,
            Hotel.name,
            Hotel.city,
            Hotel.stars,
            Hotel.manager_id,
            Hotel.is_active,
            User.email.label("manager_email")
        )
        .outerjoin(User, User.id == Hotel.manager_id)
        .order_by(Hotel.id)
    )

    return db.execute(query).mappings().all()


def get_managed_hotels(
    db: Session,
    current_user: User
) -> list[Hotel]:

    query = select(Hotel).where(
        Hotel.is_active.is_(True)
    )

    if current_user.role != "admin":
        query = query.where(
            Hotel.manager_id == current_user.id
        )

    query = query.order_by(Hotel.id)

    return list(db.scalars(query).all())