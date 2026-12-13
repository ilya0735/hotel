from sqlalchemy import delete

from app.db.connection import SessionLocal
from app.db.models import Hotel, RoomCategory, Availability


def clear_db():
    with SessionLocal.begin() as session:
        session.execute(delete(Availability))
        session.execute(delete(RoomCategory))
        session.execute(delete(Hotel))




if __name__ == "__main__":
    answer = input("Ща мы снесем бд, делаем? газ/не газ: ")

    if answer.strip() in ("газ", "ufp"):
        clear_db()
        print("Все отели снесены")
    else:
        print("Очистка отменена")