from sqlalchemy import delete

from app.database import SessionLocal
from app.models import Hotel, Room


def clear_db():
    with SessionLocal.begin() as session:
        session.execute(delete(Room))
        session.execute(delete(Hotel))


if __name__ == "__main__":
    answer = input("Ща мы снесем бд, делаем? Газ/Не газ: ")

    if answer.strip() == "Газ":
        clear_db()
        print("Все отели и номера снесены")
    else:
        print("Очистка отменена")