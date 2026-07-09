import pytest

from app.core.db import get_session, session_scope


def test_get_session_outside_scope_raises() -> None:
    with pytest.raises(RuntimeError, match="session_scope"):
        get_session()


@pytest.mark.requires_db
def test_session_scope_exposes_same_session() -> None:
    with session_scope() as session:
        assert get_session() is session
