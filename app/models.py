from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    String,
    UniqueConstraint, Date, Numeric, Integer,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Hotel(Base):
    __tablename__ = "hotels"
    __table_args__ = (
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_hotels_stars"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))
    stars: Mapped[int] = mapped_column(Integer)


class RoomCategory(Base):
    __tablename__ = "room_categories"
    __table_args__ = (
        UniqueConstraint("hotel_id", "name", name="uq_category_hotel_name"),
        UniqueConstraint("hotel_id", "id", name="uq_category_hotel_id"),
        CheckConstraint("capacity > 0", name="ck_category_capacity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.id"))
    name: Mapped[str] = mapped_column(String(100))
    capacity: Mapped[int] = mapped_column()


class Availability(Base):
    __tablename__ = "availability"
    __table_args__ = (
        UniqueConstraint("category_id", "stay_date", name="uq_availability_category_date"),
        CheckConstraint("quota >= 0", name="ck_availability_quota"),
        CheckConstraint("price_per_night > 0", name="ck_availability_price"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("room_categories.id"))
    stay_date: Mapped[date] = mapped_column(Date)
    quota: Mapped[int] = mapped_column()
    price_per_night: Mapped[Decimal] = mapped_column(Numeric(10, 2))

