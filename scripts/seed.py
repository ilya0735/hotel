from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal, engine
from app.models import Hotel, Room
from scripts.config import HOTELS

def create_hotel_with_rooms():
    with SessionLocal() as session:
        for hotel_data in HOTELS:
            hotel = session.scalar(
                select(Hotel)
                .where(Hotel.name == hotel_data["name"])
            )

            if not hotel:
                hotel = Hotel(name=hotel_data["name"], city=hotel_data["city"])
                session.add(hotel)
                session.flush()


            for room_data in hotel_data["rooms"]:
                room = session.scalar(
                    select(Room)
                    .where(
                        Room.hotel_id == hotel.id,
                        Room.number == room_data["number"],
                    )
                )

                if not room:
                    room = Room(hotel_id=hotel.id, number=room_data["number"], price_per_night=room_data["price_per_night"])
                    session.add(room)
                    session.flush()


            session.commit()
            session.close()


if __name__ == "__main__":
    create_hotel_with_rooms()
