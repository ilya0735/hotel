from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy import text

from app.db.connection import get_session
from app.dependencies.permissions import require_admin

router = APIRouter(
    prefix="/debug",
    tags=["debug"],
    dependencies=[Depends(require_admin)]
)


@router.get("/")
def home():
    return {"message": "Сервис бронирования отелей работает"}


@router.get("/db-check")
def db_check(db = Depends(get_session)):
    db_name = db.scalar(text("SELECT current_database()"))
    if db_name is None:
        raise HTTPException(status_code=500, detail="БД не подключилась")
    return {"db_name": db_name}