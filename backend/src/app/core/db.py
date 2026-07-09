from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionFactory = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)

_session_ctx: ContextVar[Session | None] = ContextVar("db_session", default=None)


def get_session() -> Session:
    session = _session_ctx.get()
    if session is None:
        raise RuntimeError(
            "DB session is not open. Wrap the operation in session_scope() "
            "(HTTP middleware, job handler, or test fixture)."
        )
    return session


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionFactory()
    token = _session_ctx.set(session)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        _session_ctx.reset(token)


def ping_database() -> None:
    get_session().execute(text("SELECT 1"))


@lru_cache
def check_database() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True
