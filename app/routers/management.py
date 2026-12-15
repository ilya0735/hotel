from fastapi import APIRouter, Depends

from app.dependencies.permissions import require_manager


router = APIRouter(
    prefix="/management",
    tags=["management"],
    dependencies=[Depends(require_manager)]
)