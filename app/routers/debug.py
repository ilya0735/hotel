from datetime import date

from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy import text, select
from sqlalchemy.orm import Session

from app.models import Hotel, RoomCategory, Availability
from app.database import get_session

router = APIRouter(prefix="/debug", tags=["debug"])


@router.get("/")
def home():
    return {"message": "Сервис бронирования отелей работает"}


@router.get("/db-check")
def db_check(db = Depends(get_session)):
    db_name = db.scalar(text("SELECT current_database()"))
    if db_name is None:
        raise HTTPException(status_code=500, detail="БД не подключилась")
    return {"db_name": db_name}


@router.get("/hotels")
def hotels1000(db = Depends(get_session)):
    query = (
        select(Hotel.__table__, RoomCategory.__table__, Availability.__table__)
        .select_from(Hotel)
        .join(RoomCategory, RoomCategory.hotel_id == Hotel.id)
        .join(Availability, Availability.category_id == RoomCategory.id)
        .limit(1000)
    )

    rows = db.execute(query).mappings().all()
    return [dict(row) for row in rows]



@router.get("/hotels")
def search(city: str, check_in: date, check_out: date, db: Session = Depends(get_session)):
    if check_in >= check_out:
        raise HTTPException(status_code=422, detail="Заезд не может быть позже выезда")


    query = (
        select(Hotel.__table__, RoomCategory.__table__, Availability.__table__)
        .select_from(Hotel)
        .join(RoomCategory, RoomCategory.hotel_id == Hotel.id)
        .join(Availability, Availability.category_id == RoomCategory.id)
        .where(
            Hotel.city == city,
            Availability.stay_date >= check_in,
            Availability.stay_date < check_out,
            Availability.quota > 0,
        )
    )

    rows = db.execute(query).mappings().all()
    return [dict(row) for row in rows]