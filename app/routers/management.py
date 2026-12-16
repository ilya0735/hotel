from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.dependencies.permissions import require_manager, get_managed_hotel
from app.db.connection import get_session
from app.db.models import Hotel, User
from app.schemas.common import PositiveId
from app.schemas.hotels import HotelResponse, HotelUpdate
from app.services.hotels import update_hotel, get_managed_hotels
from app.services.availability import read_availability_file, import_availability, delete_availability, get_availability
from app.schemas.availability import AvailabilityProcessedResponse, AvailabilityResponse
from app.schemas.room_categories import RoomCategoryResponse, RoomCategoryCreate, RoomCategoryUpdate
from app.services.room_categories import create_room_category, get_room_categories, update_room_category, \
    delete_room_category
from app.schemas.bookings import ManagementBookingResponse
from app.services.bookings import get_hotel_bookings
from app.schemas.statistics import HotelStatistics
from app.services.statistics import get_hotel_statistics
from app.core.config import MAX_EXCEL_SIZE

router = APIRouter(
    prefix="/management",
    tags=["management"],
    dependencies=[Depends(require_manager)]
)


@router.get("/hotels/{hotel_id}", response_model=HotelResponse)
def get_hotel_details(
    hotel: Hotel = Depends(get_managed_hotel)
):
    return hotel


@router.get("/hotels/{hotel_id}/statistics", response_model=HotelStatistics)
def hotel_statistics(
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    return get_hotel_statistics(db, hotel.id)


@router.patch("/hotels/{hotel_id}", response_model=HotelResponse)
def edit_hotel(
    data: HotelUpdate,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    updated_hotel = update_hotel(db, hotel, data)

    if updated_hotel is None:
        raise HTTPException(
            status_code=409,
            detail="Такой отель уже существует"
        )

    return updated_hotel


@router.post("/hotels/{hotel_id}/availability/import", response_model=AvailabilityProcessedResponse)
def upload_availability(
    file: UploadFile,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Допускаются только файлы .xlsx"
        )

    if file.size is not None and file.size > MAX_EXCEL_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Размер файла превышает 5 МБ"
        )

    try:
        rows = read_availability_file(file.file)
        processed = import_availability(db, hotel.id, rows)

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    return {"processed": processed}


@router.post(
    "/hotels/{hotel_id}/room-categories",
    response_model=RoomCategoryResponse,
    status_code=201
)
def add_room_category(
    data: RoomCategoryCreate,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    category = create_room_category(db, hotel.id, data)

    if category is None:
        raise HTTPException(
            status_code=409,
            detail="Категория с таким названием уже существует"
        )

    return category


@router.get("/hotels/{hotel_id}/room-categories", response_model=list[RoomCategoryResponse])
def list_room_categories(
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    return get_room_categories(db, hotel.id)



@router.patch("/hotels/{hotel_id}/room-categories/{category_id}", response_model=RoomCategoryResponse)
def edit_room_category(
    category_id: PositiveId,
    data: RoomCategoryUpdate,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    try:
        category = update_room_category(
            db, hotel.id, category_id, data
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    if category is None:
        raise HTTPException(
            status_code=404,
            detail="Категория не найдена"
        )

    return category


@router.delete("/hotels/{hotel_id}/room-categories/{category_id}", response_model=RoomCategoryResponse)
def remove_room_category(
    category_id: PositiveId,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    try:
        category = delete_room_category(
            db, hotel.id, category_id
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    if category is None:
        raise HTTPException(
            status_code=404,
            detail="Категория не найдена"
        )

    return category


@router.delete(
    "/hotels/{hotel_id}/room-categories/{category_id}/availability",
    response_model=AvailabilityProcessedResponse
)
def remove_availability(
    category_id: PositiveId,
    date_from: date,
    date_to: date,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    if date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="Некорректный диапазон дат"
        )

    try:
        processed = delete_availability(
            db, hotel.id, category_id, date_from, date_to
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    if not processed:
        raise HTTPException(
            status_code=404,
            detail="Записи доступности не найдены"
        )

    return {"processed": processed}


@router.get("/hotels/{hotel_id}/availability", response_model=list[AvailabilityResponse])
def list_availability(
    date_from: date,
    date_to: date,
    category_id: PositiveId | None = None,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    if date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="Некорректный диапазон дат"
        )

    return get_availability(
        db, hotel.id, date_from, date_to, category_id
    )


@router.get("/hotels/{hotel_id}/bookings", response_model=list[ManagementBookingResponse])
def list_hotel_bookings(
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: PositiveId | None = None,
    status: Literal["confirmed", "cancelled"] | None = None,
    hotel: Hotel = Depends(get_managed_hotel),
    db: Session = Depends(get_session)
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="Некорректный диапазон дат"
        )

    return get_hotel_bookings(
        db, hotel.id, date_from, date_to, category_id, status
    )


@router.get("/hotels", response_model=list[HotelResponse])
def list_managed_hotels(
    current_user: User = Depends(require_manager),
    db: Session = Depends(get_session)
):
    return get_managed_hotels(db, current_user)