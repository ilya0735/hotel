import os


os.environ.setdefault("POSTGRES_USER", "test")
os.environ.setdefault("POSTGRES_PASSWORD", "test")
os.environ.setdefault("POSTGRES_DB", "hotel_test")
os.environ.setdefault("POSTGRES_PORT", "5432")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("SESSION_SECRET_KEY", "unit-tests-only")
