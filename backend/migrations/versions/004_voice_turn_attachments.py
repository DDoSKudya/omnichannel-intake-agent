"""voice turn attachments

Revision ID: 004_voice_turn_attachments
Revises: 003_request_status_default_open
Create Date: 2026-07-10 04:15:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "004_voice_turn_attachments"
down_revision: str | Sequence[str] | None = "003_request_status_default_open"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "voice_turn_attachments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("voice_turn_id", postgresql.UUID(as_uuid=True), nullable=False),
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
        sa.ForeignKeyConstraint(["voice_turn_id"], ["voice_turns.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_voice_turn_attachments_turn_created_at",
        "voice_turn_attachments",
        ["voice_turn_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_voice_turn_attachments_turn_created_at", table_name="voice_turn_attachments")
    op.drop_table("voice_turn_attachments")
