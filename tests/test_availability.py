from datetime import date, timedelta
from io import BytesIO

import pytest
from openpyxl import Workbook

from app.services.availability import read_availability_file


def make_workbook(headers, rows) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)

    file = BytesIO()
    workbook.save(file)
    workbook.close()
    file.seek(0)
    return file


def test_invalid_excel_headers():
    headers = ("Категория", "Дата", "Выделено номеров", "Цена за неделю")
    day = date.today() + timedelta(days=1)
    rows = [("Стандарт", day, 3, 5000)]

    with make_workbook(headers, rows) as file:
        with pytest.raises(ValueError, match="Некорректные заголовки таблицы"):
            read_availability_file(file)


def test_duplicate_availability():
    headers = ("Категория", "Дата", "Выделено номеров", "Цена за ночь")
    day = date.today() + timedelta(days=1)
    rows = [
        ("Стандарт", day, 3, 5000),
        ("Стандарт", day, 2, 5500),
    ]

    with make_workbook(headers, rows) as file:
        with pytest.raises(ValueError, match="Строка 3: повторная запись"):
            read_availability_file(file)
