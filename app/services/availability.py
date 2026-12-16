from collections.abc import Sequence
from datetime import date, timedelta
from openpyxl.utils.exceptions import InvalidFileException
from typing import BinaryIO
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError

from openpyxl import load_workbook
from pydantic import ValidationError
from sqlalchemy import select, func, and_, RowMapping
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.schemas.availability import AvailabilityImport
from app.db.models import RoomCategory, Booking, Availability, Hotel
from app.core.config import MAX_IMPORT_ROWS

EXPECTED_HEADERS = (
    "Категория",
    "Дата",
    "Выделено номеров",
    "Цена за ночь"
)


def read_availability_file(file: BinaryIO) -> list[AvailabilityImport]:
    workbook = None

    try:
        workbook = load_workbook(file, read_only=True, data_only=True)
        sheet = workbook.active

        if sheet is None or not hasattr(sheet, "iter_rows"):
            raise ValueError("Нет активного листа с данными")

        headers = next(
            sheet.iter_rows(min_row=1, max_row=1, values_only=True),
            None
        )

        if headers != EXPECTED_HEADERS:
            raise ValueError("Некорректные заголовки таблицы")

        rows = []
        seen = set()

        for number, row in enumerate(
            sheet.iter_rows(min_row=2, values_only=True),
            start=2
        ):
            if number > MAX_IMPORT_ROWS + 1:
                raise ValueError(
                    f"Файл содержит более {MAX_IMPORT_ROWS} строк"
                )

            if all(value is None for value in row):
                continue

            if len(row) != 4:
                raise ValueError(f"Строка {number} должна содержать 4 столбца")

            try:
                item = AvailabilityImport(
                    category_name=row[0],
                    stay_date=row[1],
                    quota=row[2],
                    price_per_night=row[3]
                )
            except ValidationError as exc:
                error = exc.errors()[0]
                raise ValueError(
                    f"Строка {number}, поле {error['loc'][0]}: {error['msg']}"
                ) from exc


            key = (item.category_name, item.stay_date)

            if key in seen:
                raise ValueError(
                    f"Строка {number}: повторная запись "
                    f"для категории {item.category_name} на {item.stay_date}"
                )

            seen.add(key)
            rows.append(item)


        if not rows:
            raise ValueError("Файл не содержит данных")

        return rows

    except (
            BadZipFile,
            InvalidFileException,
            KeyError,
            OSError,
            EOFError,
            IndexError,
            ParseError
    ) as exc:
        raise ValueError(
            "Файл повреждён или имеет некорректный формат"
        ) from exc

    finally:
        if workbook is not None:
            workbook.close()


def _get_category_ids(
    db: Session,
    hotel_id: int,
    rows: list[AvailabilityImport]
) -> dict[str, int]:

    stmt = select(
        RoomCategory.name,
        RoomCategory.id
    ).where(
        RoomCategory.hotel_id == hotel_id
    )

    categories = dict(db.execute(stmt).all())

    for row in rows:
        if row.category_name not in categories:
            raise ValueError(
                f"Категория '{row.category_name}' не найдена в отеле"
            )

    return categories


def _get_booked_rooms(
    db: Session,
    category_ids: list[int],
    date_from: date,
    date_to: date
) -> dict[tuple[int, date], int]:

    stmt = select(
        Booking.category_id,
        Booking.check_in,
        Booking.check_out
    ).where(
        Booking.category_id.in_(category_ids),
        Booking.status == "confirmed",
        Booking.check_in <= date_to,
        Booking.check_out > date_from
    )

    bookings = db.execute(stmt).all()

    booked_rooms = {}

    for booking in bookings:
        day = max(booking.check_in, date_from)

        while day < booking.check_out and day <= date_to:
            key = (booking.category_id, day)

            booked_rooms[key] = booked_rooms.get(key, 0) + 1

            day += timedelta(days=1)

    return booked_rooms


def import_availability(
    db: Session,
    hotel_id: int,
    rows: list[AvailabilityImport]
) -> int:

    categories = _get_category_ids(db, hotel_id, rows)

    date_from = min(row.stay_date for row in rows)
    date_to = max(row.stay_date for row in rows)

    category_ids = list(categories.values())

    hotel = db.scalar(
        select(Hotel.id)
        .where(
            Hotel.id == hotel_id,
            Hotel.is_active.is_(True)
        )
        .with_for_update()
    )

    if hotel is None:
        raise ValueError("Отель не найден или отключён")

    db.execute(
        select(Availability.id)
        .where(
            Availability.category_id.in_(category_ids),
            Availability.stay_date >= date_from,
            Availability.stay_date <= date_to
        )
        .order_by(Availability.category_id, Availability.stay_date)
        .with_for_update()
    ).all()

    booked_rooms = _get_booked_rooms(
        db,
        category_ids,
        date_from,
        date_to
    )

    values = []

    for row in rows:
        category_id = categories[row.category_name]

        booked = booked_rooms.get((category_id, row.stay_date), 0)

        quota = row.quota - booked

        if quota < 0:
            raise ValueError(
                f"Категория '{row.category_name}' на {row.stay_date}: "
                f"уже забронировано {booked} номеров"
            )

        values.append({
            "category_id": category_id,
            "stay_date": row.stay_date,
            "quota": quota,
            "price_per_night": row.price_per_night
        })

    stmt = insert(Availability).values(values)

    stmt = stmt.on_conflict_do_update(
        index_elements=[
            Availability.category_id,
            Availability.stay_date
        ],
        set_={
            "quota": stmt.excluded.quota,
            "price_per_night": stmt.excluded.price_per_night
        }
    )

    db.execute(stmt)
    db.commit()

    return len(values)


def delete_availability(
    db: Session,
    hotel_id: int,
    category_id: int,
    date_from: date,
    date_to: date
) -> int:

    stmt = (
        select(Availability)
        .join(RoomCategory)
        .where(
            RoomCategory.hotel_id == hotel_id,
            Availability.category_id == category_id,
            Availability.stay_date >= date_from,
            Availability.stay_date <= date_to
        )
        .order_by(Availability.stay_date)
        .with_for_update(of=Availability)
    )

    availability = db.scalars(stmt).all()

    if not availability:
        return 0

    booked_rooms = _get_booked_rooms(
        db, [category_id], date_from, date_to
    )

    if booked_rooms:
        raise ValueError(
            "На указанные даты существуют бронирования"
        )

    for item in availability:
        db.delete(item)

    db.commit()

    return len(availability)


def get_availability(
    db: Session,
    hotel_id: int,
    date_from: date,
    date_to: date,
    category_id: int | None = None
) -> Sequence[RowMapping]:

    booked_rooms = func.count(Booking.id)

    query = (
        select(
            RoomCategory.id.label("category_id"),
            RoomCategory.name.label("category_name"),
            Availability.stay_date,
            (Availability.quota + booked_rooms).label("total_rooms"),
            booked_rooms.label("booked_rooms"),
            Availability.quota,
            Availability.price_per_night
        )
        .select_from(Availability)
        .join(RoomCategory)
        .outerjoin(
            Booking,
            and_(
                Booking.category_id == Availability.category_id,
                Booking.check_in <= Availability.stay_date,
                Booking.check_out > Availability.stay_date,
                Booking.status == "confirmed"
            )
        )
        .where(
            RoomCategory.hotel_id == hotel_id,
            Availability.stay_date >= date_from,
            Availability.stay_date <= date_to
        )
        .group_by(Availability.id, RoomCategory.id)
        .order_by(Availability.stay_date, RoomCategory.id)
    )

    if category_id is not None:
        query = query.where(RoomCategory.id == category_id)

    return db.execute(query).mappings().all()