from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class UserRoleUpdate(BaseModel):
    role: Literal["user", "manager", "admin"]


class UserStatusUpdate(BaseModel):
    is_active: bool