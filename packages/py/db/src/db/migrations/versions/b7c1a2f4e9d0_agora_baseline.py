"""Agora baseline: people, sessions, Orbitae, memberships, Flussi, messages, bookmarks, reminders.

Revision ID: b7c1a2f4e9d0
Revises:
Create Date: 2025-01-01 00:00:00
"""

from alembic import op
import sqlalchemy as sa

revision = "b7c1a2f4e9d0"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agora_user",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("accent", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index(op.f("ix_agora_user_username"), "agora_user", ["username"], unique=True)

    op.create_table(
        "agora_session",
        sa.Column("token", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("token"),
    )
    op.create_index(op.f("ix_agora_session_user_id"), "agora_session", ["user_id"], unique=False)

    op.create_table(
        "agora_space",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("owner_id", sa.String(), nullable=False),
        sa.Column("join_code", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("join_code"),
    )
    op.create_index(op.f("ix_agora_space_owner_id"), "agora_space", ["owner_id"], unique=False)

    op.create_table(
        "agora_member",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("space_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("banned", sa.Boolean(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agora_member_space_id"), "agora_member", ["space_id"], unique=False)
    op.create_index(op.f("ix_agora_member_user_id"), "agora_member", ["user_id"], unique=False)

    op.create_table(
        "agora_channel",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("space_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("topic", sa.String(), nullable=False),
        sa.Column("slowmode", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agora_channel_space_id"), "agora_channel", ["space_id"], unique=False)

    op.create_table(
        "agora_message",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("channel_id", sa.String(), nullable=False),
        sa.Column("author_id", sa.String(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column("thread_root_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agora_message_channel_id"), "agora_message", ["channel_id"], unique=False)
    op.create_index(op.f("ix_agora_message_author_id"), "agora_message", ["author_id"], unique=False)
    op.create_index(op.f("ix_agora_message_thread_root_id"), "agora_message", ["thread_root_id"], unique=False)

    op.create_table(
        "agora_bookmark",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("message_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agora_bookmark_user_id"), "agora_bookmark", ["user_id"], unique=False)
    op.create_index(op.f("ix_agora_bookmark_message_id"), "agora_bookmark", ["message_id"], unique=False)

    op.create_table(
        "agora_reminder",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column("channel_id", sa.String(), nullable=True),
        sa.Column("message_id", sa.String(), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_agora_reminder_user_id"), "agora_reminder", ["user_id"], unique=False)
    op.create_index(op.f("ix_agora_reminder_due_at"), "agora_reminder", ["due_at"], unique=False)


def downgrade() -> None:
    op.drop_table("agora_reminder")
    op.drop_table("agora_bookmark")
    op.drop_table("agora_message")
    op.drop_table("agora_channel")
    op.drop_table("agora_member")
    op.drop_table("agora_space")
    op.drop_table("agora_session")
    op.drop_table("agora_user")
