from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi_swagger_ui_theme import setup_swagger_ui_theme
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.core import config
from app.routers.debug import router as debug_router
from app.routers.hotels import router as hotel_router
from app.routers.auth import router as auth_router
from app.routers.bookings import router as booking_router
from app.routers.admin import router as admin_router
from app.routers.management import router as management_router

from app.db.connection import Base, engine

app = FastAPI(title=config.APP_TITLE, docs_url=None)


@app.exception_handler(401)
@app.exception_handler(403)
def access_error_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers
    )


app.add_middleware(
    SessionMiddleware,
    secret_key=config.SESSION_SECRET_KEY,
    session_cookie="hotel_session",
    max_age=config.SESSION_MAX_AGE,
    same_site="lax",
    https_only=False
)

setup_swagger_ui_theme(
    app,
    swagger_ui_parameters={"defaultModelsExpandDepth": 1}
)


app.include_router(hotel_router)
app.include_router(auth_router)
app.include_router(booking_router)
app.include_router(management_router)
app.include_router(admin_router)
app.include_router(debug_router)

Base.metadata.create_all(bind=engine)
