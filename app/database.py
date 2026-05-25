from collections.abc import Generator
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import get_settings


settings = get_settings()

Base = declarative_base()

connection_string = quote_plus(
    (
        f"DRIVER={{{settings.mssql_driver}}};"
        f"SERVER={settings.mssql_host};"
        f"DATABASE={settings.mssql_database};"
        f"Trusted_Connection=yes;"
        f"TrustServerCertificate={settings.mssql_trust_server_certificate};"
    )
)

DATABASE_URL = f"mssql+pyodbc:///?odbc_connect={connection_string}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()