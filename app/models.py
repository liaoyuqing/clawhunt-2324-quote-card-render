"""ORM 模型。

所有业务表统一 7 个公共字段：id(UUID) / org_id / site_id / created_at /
created_by / updated_at / deleted_at（软删除）。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy import JSON, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _json_type():
    """JSON 在 PostgreSQL 上用 JSONB，其余方言退回 JSON。"""
    return JSON().with_variant(JSONB, "postgresql")


class BusinessBase:
    """业务表统一 7 字段。"""

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IpOutput(BusinessBase, Base):
    """个人 IP 输出条目（节目/栏目下的一条内容）。"""

    __tablename__ = "ip_outputs"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    program_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    __table_args__ = (Index("ix_ip_outputs_org_site", "org_id", "site_id"),)


class IpOutputVersion(BusinessBase, Base):
    """金句版本。content 里存渲染产物（image_key / template_id）。"""

    __tablename__ = "ip_output_versions"

    output_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ip_outputs.id"), nullable=False, index=True)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[dict | None] = mapped_column(_json_type(), nullable=True)


class IpOutputReviewItem(BusinessBase, Base):
    """复核队列条目：只有 approved 的金句能渲染正式版。"""

    __tablename__ = "ip_output_review_items"

    output_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ip_outputs.id"), nullable=False, index=True)
    version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ip_output_versions.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (Index("ix_ip_output_review_items_version_id", "version_id"),)


class IpQuoteCardRender(BusinessBase, Base):
    """一次渲染任务的产物记录。"""

    __tablename__ = "ip_quote_card_renders"

    output_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ip_outputs.id"), nullable=False, index=True)
    version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ip_output_versions.id"), nullable=False, index=True)
    template_id: Mapped[str] = mapped_column(String(40), nullable=False)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    image_key: Mapped[str] = mapped_column(String(400), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
