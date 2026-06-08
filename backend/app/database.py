from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy import inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def reset_db_if_schema_incomplete(
    required_tables: set[str],
    required_columns: dict[str, set[str]] | None = None,
) -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    required_columns = required_columns or {}
    has_tables = required_tables.issubset(existing_tables)
    has_columns = True
    for table_name, column_names in required_columns.items():
        if table_name not in existing_tables:
            has_columns = False
            break
        existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
        if not column_names.issubset(existing_columns):
            has_columns = False
            break

    if has_tables and has_columns:
        return
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
