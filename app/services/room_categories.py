from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import RoomCategory, Booking, Availability
from app.schemas.room_categories import RoomCategoryCreate, RoomCategoryUpdate


def create_room_category(
    db: Session,
    hotel_id: int,
    data: RoomCategoryCreate
) -> RoomCategory | None:

    stmt = (
        insert(RoomCategory)
        .values(
            hotel_id=hotel_id,
            name=data.name,
            capacity=data.capacity
        )
        .on_conflict_do_nothing(
            index_elements=[RoomCategory.hotel_id, RoomCategory.name]
        )
        .returning(RoomCategory)
    )

    category = db.scalar(stmt)
    db.commit()

    return category


def get_room_categories(
    db: Session,
    hotel_id: int
) -> list[RoomCategory]:

    query = (
        select(RoomCategory)
        .where(RoomCategory.hotel_id == hotel_id)
        .order_by(RoomCategory.id)
    )

    return list(db.scalars(query).all())


def _get_room_category(
    db: Session,
    hotel_id: int,
    category_id: int
) -> RoomCategory | None:

    query = (
        select(RoomCategory)
        .where(
            RoomCategory.id == category_id,
            RoomCategory.hotel_id == hotel_id
        )
        .with_for_update()
    )

    return db.scalar(query)


def update_room_category(
    db: Session,
    hotel_id: int,
    category_id: int,
    data: RoomCategoryUpdate
) -> RoomCategory | None:

    category = _get_room_category(db, hotel_id, category_id)

    if category is None:
        return None

    if data.name is not None:
        category.name = data.name

    if data.capacity is not None:
        if data.capacity < category.capacity:
            query = (
                select(Booking.id)
                .where(
                    Booking.category_id == category_id,
                    Booking.status == "confirmed",
                    Booking.check_out > date.today(),
                    Booking.guests > data.capacity
                )
                .limit(1)
            )

            if db.scalar(query) is not None:
                raise ValueError(
                    "Новая вместимость меньше количества гостей "
                    "в существующих бронированиях"
                )

        if data.name is not None:
            category.name = data.name

        if data.capacity is not None:
            category.capacity = data.capacity

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()

        if exc.orig.diag.constraint_name == "uq_category_hotel_name":
            raise ValueError("Категория с таким названием уже существует")

        raise

    return category


def delete_room_category(
    db: Session,
    hotel_id: int,
    category_id: int
) -> RoomCategory | None:

    category = _get_room_category(db, hotel_id, category_id)

    if category is None:
        return None

    has_bookings = db.scalar(
        select(Booking.id)
        .where(Booking.category_id == category_id)
        .limit(1)
    )

    if has_bookings is not None:
        raise ValueError("У категории есть бронирования")

    has_availability = db.scalar(
        select(Availability.id)
        .where(Availability.category_id == category_id)
        .limit(1)
    )

    if has_availability is not None:
        raise ValueError("У категории есть записи доступности")

    db.delete(category)
    db.commit()

    return category

