from collections.abc import Generator

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase

from app.core import config

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=config.POSTGRES_USER,
    password=config.POSTGRES_PASSWORD,
    host=config.DB_HOST,
    port=config.POSTGRES_PORT,
    database=config.POSTGRES_DB,
)

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(bind=engine)


def get_session() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session


class Base(DeclarativeBase):
    pass