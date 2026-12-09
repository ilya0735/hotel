from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal, engine
from app.models import Hotel, Room

def create_hotel_with_rooms():
    with SessionLocal() as session:
        hotel = session.scalar(
            select(Hotel)
            .where(Hotel.name == "Отель для теста")
        )

        if not hotel:
            hotel = Hotel(name="Отель для теста", city="Казань")
            session.add(hotel)
            session.flush()


        rooms_data = [
            ["101", Decimal(228.00)],
            ["102", Decimal(1337.00)],
            ["103", Decimal(6767.00)],
        ]

        for room_number, room_price in rooms_data:
            room = session.scalar(
                select(Room)
                .where(
                    Room.hotel_id == hotel.id,
                    Room.number == room_number,
                )
            )

            if not room:
                room = Room(hotel_id=hotel.id, number=room_number, price_per_night=room_price)
                session.add(room)
                session.flush()


        session.commit()
        session.close()


if __name__ == "__main__":
    create_hotel_with_rooms()
