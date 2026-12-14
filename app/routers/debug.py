from datetime import date

from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy import text, select
from sqlalchemy.orm import Session

from app.db.models import Hotel, RoomCategory, Availability
from app.db.connection import get_session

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
def hotels(db: Session = Depends(get_session)):
    query = (
        select(Hotel.__table__)
        .select_from(Hotel)
    )

    rows = db.execute(query).mappings().all()
    return [dict(row) for row in rows]