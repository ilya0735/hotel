from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy import text

from ..database import get_session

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