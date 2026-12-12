from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, EmailStr


class HotelSearchResult(BaseModel):
    id: int
    name: str
    stars: int = Field(ge=1, le=5)
    price_from: Decimal
    avg_price_per_night: Decimal


class RoomCategorySearchResult(BaseModel):
    id: int
    name: str
    capacity: int
    total_price: Decimal
    avg_price_per_night: Decimal


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
