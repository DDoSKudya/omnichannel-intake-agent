"""initial schema

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-07-09 16:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "intake_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False),
        sa.Column("request_type", sa.String(length=64), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("needs_human", sa.Boolean(), nullable=False),
        sa.Column("source_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("analysis_provider", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("voice_session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_intake_requests_channel", "intake_requests", ["channel"], unique=False)
    op.create_index(
        "ix_intake_requests_created_at", "intake_requests", ["created_at"], unique=False
    )
    op.create_index(
        "ix_intake_requests_needs_human", "intake_requests", ["needs_human"], unique=False
    )
    op.create_index(
        "ix_intake_requests_request_type", "intake_requests", ["request_type"], unique=False
    )

    op.create_table(
        "voice_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("current_step", sa.String(length=64), nullable=False),
        sa.Column("collected_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("intake_request_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["intake_request_id"], ["intake_requests.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_voice_sessions_status_created_at",
        "voice_sessions",
        ["status", "created_at"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_intake_requests_voice_session_id",
        "intake_requests",
        "voice_sessions",
        ["voice_session_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "voice_turns",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("step_key", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["session_id"], ["voice_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_voice_turns_session_created_at",
        "voice_turns",
        ["session_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("key"),
    )


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_index("ix_voice_turns_session_created_at", table_name="voice_turns")
    op.drop_table("voice_turns")
    op.drop_constraint("fk_intake_requests_voice_session_id", "intake_requests", type_="foreignkey")
    op.drop_index("ix_voice_sessions_status_created_at", table_name="voice_sessions")
    op.drop_table("voice_sessions")
    op.drop_index("ix_intake_requests_request_type", table_name="intake_requests")
    op.drop_index("ix_intake_requests_needs_human", table_name="intake_requests")
    op.drop_index("ix_intake_requests_created_at", table_name="intake_requests")
    op.drop_index("ix_intake_requests_channel", table_name="intake_requests")
    op.drop_table("intake_requests")
