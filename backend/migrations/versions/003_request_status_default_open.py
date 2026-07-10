"""request status default open

Revision ID: 003_request_status_default_open
Revises: 002_attachments_voice_client
Create Date: 2026-07-10 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "003_request_status_default_open"
down_revision: str | Sequence[str] | None = "002_attachments_voice_client"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "intake_requests",
        "status",
        server_default="open",
        existing_type=sa.String(length=32),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "intake_requests",
        "status",
        server_default=None,
        existing_type=sa.String(length=32),
        existing_nullable=False,
    )
