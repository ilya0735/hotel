import os
from datetime import timedelta


APP_TITLE = "Бронирование отелей"


POSTGRES_USER = os.environ["POSTGRES_USER"]
POSTGRES_PASSWORD = os.environ["POSTGRES_PASSWORD"]
POSTGRES_DB = os.environ["POSTGRES_DB"]
POSTGRES_PORT = int(os.environ["POSTGRES_PORT"])
DB_HOST = os.environ["DB_HOST"]


JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_LIFETIME = timedelta(days=365)

MAX_EXCEL_SIZE = 5 * 1024 * 1024
MAX_IMPORT_ROWS = 10000