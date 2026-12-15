from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    String,
    UniqueConstraint, Date, Numeric, Integer, DateTime, func, true,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.connection import Base


class Hotel(Base):
    __tablename__ = "hotels"
    __table_args__ = (
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_hotels_stars"),
        UniqueConstraint("name", "city",name="uq_hotel_name_city"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    city: Mapped[str] = mapped_column(String(100))
    stars: Mapped[int] = mapped_column(Integer)
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    is_active: Mapped[bool] = mapped_column(server_default=true())


class RoomCategory(Base):
    __tablename__ = "room_categories"
    __table_args__ = (
        UniqueConstraint("hotel_id", "name", name="uq_category_hotel_name"),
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


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'manager', 'admin')",
            name="ck_users_role"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), server_default="user")
    is_active: Mapped[bool] = mapped_column(server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "check_out > check_in",
            name="ck_bookings_dates"
        ),
        CheckConstraint(
            "guests > 0",
            name="ck_bookings_guests"
        ),
        CheckConstraint(
            "total_price > 0",
            name="ck_bookings_total_price"
        ),
        CheckConstraint(
            "status IN ('confirmed', 'cancelled')",
            name="ck_bookings_status"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("room_categories.id"))
    check_in: Mapped[date] = mapped_column(Date)
    check_out: Mapped[date] = mapped_column(Date)
    guests: Mapped[int] = mapped_column(Integer)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(20), server_default="confirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))