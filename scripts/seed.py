import json
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.db.connection import SessionLocal
from app.db.models import Hotel, RoomCategory, Availability


def seed():
    data_path = Path(__file__).with_name("hotels.json")

    with data_path.open(encoding="utf-8") as file:
        hotels = json.load(file)

    with SessionLocal.begin() as session:
        for hotel_data in hotels:

            hotel = session.scalar(
                select(Hotel)
                .where(
                    Hotel.name == hotel_data["name"],
                    Hotel.city == hotel_data["city"]
                )

            )

            if not hotel:
                hotel = Hotel(name=hotel_data["name"], city=hotel_data["city"], stars=hotel_data["stars"])
                session.add(hotel)
                session.flush()


            for category_data in hotel_data["categories"]:

                room_category = session.scalar(
                    select(RoomCategory)
                    .where(
                        RoomCategory.name == category_data["name"],
                        RoomCategory.hotel_id == hotel.id
                    )
                )

                if not room_category:
                    room_category = RoomCategory(
                        hotel_id=hotel.id,
                        name=category_data["name"],
                        capacity=category_data["capacity"]
                    )

                    session.add(room_category)
                    session.flush()


                for availability_data in category_data["availability"]:
                    stay_date = date.fromisoformat(availability_data["stay_date"])

                    availability = session.scalar(
                        select(Availability)
                        .where(
                            Availability.stay_date == stay_date,
                            Availability.category_id == room_category.id,

                        )
                    )

                    if not availability:
                        availability = Availability(
                            category_id=room_category.id,
                            stay_date=stay_date,
                            quota=availability_data["quota"],
                            price_per_night=availability_data["price_per_night"]
                        )

                        session.add(availability)
                        session.flush()



if __name__ == "__main__":
    seed()
