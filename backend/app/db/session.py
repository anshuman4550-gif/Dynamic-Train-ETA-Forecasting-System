"""SQLAlchemy database session (optional PostgreSQL)."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.database_echo,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


_db_check_result: bool | None = None


def check_database_connection() -> bool:
    """Return True if PostgreSQL is reachable (result cached after first probe)."""
    global _db_check_result
    if _db_check_result is not None:
        return _db_check_result
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        _db_check_result = True
    except Exception:
        _db_check_result = False
    return _db_check_result
