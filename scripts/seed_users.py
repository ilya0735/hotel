from secrets import token_urlsafe

from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert

from app.core.security import hash_password
from app.db.connection import SessionLocal
from app.db.models import Hotel, User


DEMO_USERS = (
    ("user@example.com", "user"),
    ("manager@example.com", "manager"),
    ("admin@example.com", "admin"),
)

MANAGER_HOTELS = (
    ("Садовая слобода", "Москва"),
    ("Утро у моря", "Сочи"),
)


def seed_users() -> None:
    messages = []

    with SessionLocal.begin() as db:
        for email, role in DEMO_USERS:
            password = token_urlsafe(12)
            stmt = (
                insert(User)
                .values(
                    email=email,
                    hashed_password=hash_password(password),
                    role=role,
                )
                .on_conflict_do_nothing(index_elements=[User.email])
                .returning(User.id)
            )
            user_id = db.scalar(stmt)

            if user_id is None:
                messages.append(f"{email} уже существует. Аккаунт оставлен без изменений.")
                continue

            messages.append(f"{role} | {email} | пароль: {password}")

            if role == "manager":
                for name, city in MANAGER_HOTELS:
                    hotel_id = db.scalar(
                        update(Hotel)
                        .where(
                            Hotel.name == name,
                            Hotel.city == city,
                            Hotel.is_active.is_(True),
                            Hotel.manager_id.is_(None),
                        )
                        .values(manager_id=user_id)
                        .returning(Hotel.id)
                    )
                    if hotel_id is None:
                        messages.append(f"  Пропущен отель «{name}» ({city}): занят, отключён или отсутствует.")
                    else:
                        messages.append(f"  Назначен отель «{name}» ({city}).")

    print("Сохраните пароли новых аккаунтов. Они выводятся только при создании.")
    for message in messages:
        print(message)


if __name__ == "__main__":
    seed_users()
