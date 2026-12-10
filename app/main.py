from fastapi import FastAPI

from .routers.debug import router as debug_router

from .database import Base, engine
from . import models

app = FastAPI(title="Бронирование отелей")
app.include_router(debug_router)


Base.metadata.create_all(bind=engine)
