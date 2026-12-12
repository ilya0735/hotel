from fastapi import FastAPI

from .routers.debug import router as debug_router
from .routers.hotels import router as hotel_router
from .routers.auth import router as auth_router

from .database import Base, engine
from . import models

app = FastAPI(title="Бронирование отелей")
app.include_router(debug_router)
app.include_router(hotel_router)
app.include_router(auth_router)


Base.metadata.create_all(bind=engine)
