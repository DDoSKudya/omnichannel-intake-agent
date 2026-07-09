from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.db import check_database


def run_migrations() -> None:
    if not check_database():
        return

    backend_root = Path(__file__).resolve().parents[3]
    config = Config(str(backend_root / "alembic.ini"))
    command.upgrade(config, "head")
