"""attachments and voice client_key

Revision ID: 002_attachments_voice_client
Revises: 001_initial_schema
Create Date: 2026-07-09 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_attachments_voice_client"
down_revision: str | Sequence[str] | None = "001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("voice_sessions", sa.Column("client_key", sa.String(length=64), nullable=True))
    op.create_index(
        "ix_voice_sessions_client_key_created_at", "voice_sessions", ["client_key", "created_at"]
    )

    op.create_table(
        "intake_attachments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("intake_request_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["intake_request_id"], ["intake_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_intake_attachments_request_created_at",
        "intake_attachments",
        ["intake_request_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_intake_attachments_request_created_at", table_name="intake_attachments")
    op.drop_table("intake_attachments")
    op.drop_index("ix_voice_sessions_client_key_created_at", table_name="voice_sessions")
    op.drop_column("voice_sessions", "client_key")
