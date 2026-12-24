"""add missing user and inventory columns

Revision ID: 20261224_01
Revises: 20260729_03
Create Date: 2026-12-24 11:35:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261224_01"
down_revision = "20260729_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("theme", sa.String(length=20), nullable=False, server_default="light"),
    )
    op.add_column(
        "users",
        sa.Column("language", sa.String(length=10), nullable=False, server_default="en"),
    )
    op.add_column("users", sa.Column("phone_number", sa.String(length=30), nullable=True))
    op.add_column("users", sa.Column("avatar_url", sa.String(length=500), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "notification_preferences",
            sa.Text(),
            nullable=True,
            server_default='{"email_alerts":true,"push_notifications":true,"critical_spoilage":true}',
        ),
    )
    op.add_column("inventory_items", sa.Column("storage_temperature", sa.Float(), nullable=True))
    op.add_column("inventory_items", sa.Column("storage_humidity", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("inventory_items", "storage_humidity")
    op.drop_column("inventory_items", "storage_temperature")
    op.drop_column("users", "notification_preferences")
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "phone_number")
    op.drop_column("users", "language")
    op.drop_column("users", "theme")
