import logging
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import DATABASE_URL

logger = logging.getLogger("harvex.database")


def _create_engine(url: str):
    connect_args = {}
    engine_kwargs = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        engine_kwargs["pool_pre_ping"] = True
        if url.startswith("postgres"):
            connect_args["connect_timeout"] = 5
    return create_engine(url, connect_args=connect_args, **engine_kwargs)


def _build_engine():
    eng = None
    try:
        eng = _create_engine(DATABASE_URL)
        if eng.dialect.name == "sqlite":
            return eng
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return eng
    except Exception as exc:
        logger.warning(
            "Database unreachable (%s); falling back to local SQLite. "
            "Update DATABASE_URL to restore persistent storage.",
            exc,
        )
        if eng is not None:
            eng.dispose()
        return _create_engine("sqlite:///./harvex.db")


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
