from fastapi import FastAPI

from .routers.debug import router
from .database import Base, engine
from . import models

app = FastAPI(title="Бронирование отелей")
app.include_router(router)


Base.metadata.create_all(bind=engine)
