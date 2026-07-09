from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import ping_database

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready() -> dict[str, str]:
    try:
        ping_database()
    except (SQLAlchemyError, RuntimeError) as exc:
        database = "session_not_open" if isinstance(exc, RuntimeError) else type(exc).__name__
        raise HTTPException(
            status_code=503,
            detail={"status": "not ready", "database": database},
        ) from exc
    return {"status": "ready", "database": "ok"}
