from typing import Any

from sqlalchemy import select

from app.core.db import get_session
from app.settings.models import AppSetting


def get_setting(key: str) -> Any | None:
    row = get_session().get(AppSetting, key)
    if row is None:
        return None
    return row.value


def upsert_setting(key: str, value: Any) -> AppSetting:
    session = get_session()
    row = session.get(AppSetting, key)
    if row is None:
        row = AppSetting(key=key, value=value)
        session.add(row)
    else:
        row.value = value
    session.flush()
    return row


def list_settings() -> dict[str, Any]:
    rows = get_session().scalars(select(AppSetting).order_by(AppSetting.key))
    return {row.key: row.value for row in rows}
