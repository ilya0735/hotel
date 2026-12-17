from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from app.main import app as api

ROOT = Path(__file__).parent
templates = Jinja2Templates(directory=ROOT / "templates")


def page(path: str, template: str, title: str) -> Route:
    async def render(request: Request):
        return templates.TemplateResponse(
            request=request,
            name=f"{template}.html",
            context={
                "page": template,
                "title": title,
                "has_session": "hotel_session" in request.cookies,
            },
            headers={"Cache-Control": "no-store"},
        )

    return Route(path, render, name=template)


app = Starlette(routes=[
    page("/", "home", "Поиск отелей"),
    page("/search", "search", "Результаты поиска"),
    page("/hotel/{id:int}", "hotel", "Номера отеля"),
    page("/favorites", "favorites", "Избранное"),
    page("/my-bookings", "bookings", "Мои бронирования"),
    page("/login", "login", "Вход"),
    page("/register", "register", "Регистрация"),
    page("/manager", "manager", "Управление отелем"),
    page("/admin", "admin", "Администрирование"),
    Mount("/static", app=StaticFiles(directory=ROOT / "static"), name="static"),
    Mount("/", app=api),
])
