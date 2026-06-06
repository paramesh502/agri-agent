"""initial schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSON

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "farmers",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", sa.String(128), unique=True, nullable=False, index=True),
        sa.Column("name", sa.String(256), nullable=True),
        sa.Column("location", sa.String(256), nullable=True),
        sa.Column("state", sa.String(128), nullable=True),
        sa.Column("district", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        "farm_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("farmer_id", UUID(as_uuid=True), sa.ForeignKey("farmers.id"), nullable=False),
        sa.Column("crop", sa.String(128), nullable=False),
        sa.Column("area_acres", sa.Float, nullable=True),
        sa.Column("soil_type", sa.String(128), nullable=True),
        sa.Column("irrigation_type", sa.String(128), nullable=True),
        sa.Column("season", sa.String(64), nullable=True),
        sa.Column("extra", JSON, default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "conversations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("farmer_id", UUID(as_uuid=True), sa.ForeignKey("farmers.id"), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("tool_calls", JSON, default=[]),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_index("ix_conversations_farmer_id", "conversations", ["farmer_id"])
    op.create_index("ix_farm_profiles_farmer_id", "farm_profiles", ["farmer_id"])


def downgrade() -> None:
    op.drop_table("conversations")
    op.drop_table("farm_profiles")
    op.drop_table("farmers")
