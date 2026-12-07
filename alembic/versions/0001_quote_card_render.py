"""quote card render tables

Revision ID: 0001_quote_card_render
Revises:
Create Date: 2026-12-07

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_quote_card_render"
down_revision = None
branch_labels = None
depends_on = None

JSONB = postgresql.JSONB(astext_type=sa.Text())


def upgrade() -> None:
    op.create_table(
        "ip_outputs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("program_ref", sa.String(length=120), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ip_outputs_org_id", "ip_outputs", ["org_id"])
    op.create_index("ix_ip_outputs_site_id", "ip_outputs", ["site_id"])
    op.create_index("ix_ip_outputs_program_ref", "ip_outputs", ["program_ref"])
    op.create_index("ix_ip_outputs_org_site", "ip_outputs", ["org_id", "site_id"])

    op.create_table(
        "ip_output_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("output_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("quote_text", sa.Text(), nullable=False),
        sa.Column("content", JSONB, nullable=True),
        sa.ForeignKeyConstraint(["output_id"], ["ip_outputs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ip_output_versions_org_id", "ip_output_versions", ["org_id"])
    op.create_index("ix_ip_output_versions_site_id", "ip_output_versions", ["site_id"])
    op.create_index("ix_ip_output_versions_output_id", "ip_output_versions", ["output_id"])
    op.create_index("ix_ip_output_versions_output_id2", "ip_output_versions", ["output_id"], unique=False)

    op.create_table(
        "ip_output_review_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("output_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["output_id"], ["ip_outputs.id"]),
        sa.ForeignKeyConstraint(["version_id"], ["ip_output_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ip_output_review_items_org_id", "ip_output_review_items", ["org_id"])
    op.create_index("ix_ip_output_review_items_site_id", "ip_output_review_items", ["site_id"])
    op.create_index("ix_ip_output_review_items_output_id", "ip_output_review_items", ["output_id"])
    op.create_index("ix_ip_output_review_items_version_id", "ip_output_review_items", ["version_id"])
    op.create_index("ix_ip_output_review_items_status", "ip_output_review_items", ["status"])

    op.create_table(
        "ip_quote_card_renders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("output_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("template_id", sa.String(length=40), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("image_key", sa.String(length=400), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("line_count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["output_id"], ["ip_outputs.id"]),
        sa.ForeignKeyConstraint(["version_id"], ["ip_output_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ip_quote_card_renders_org_id", "ip_quote_card_renders", ["org_id"])
    op.create_index("ix_ip_quote_card_renders_site_id", "ip_quote_card_renders", ["site_id"])
    op.create_index("ix_ip_quote_card_renders_output_id", "ip_quote_card_renders", ["output_id"])
    op.create_index("ix_ip_quote_card_renders_version_id", "ip_quote_card_renders", ["version_id"])


def downgrade() -> None:
    op.drop_table("ip_quote_card_renders")
    op.drop_table("ip_output_review_items")
    op.drop_table("ip_output_versions")
    op.drop_table("ip_outputs")
