"""复核闸门：只有复核队列中 approved 的金句能渲染正式版。

对接点：本单不依赖其他工单的线上接口，默认从本地 ip_output_review_items 表
读取复核状态；若平台侧复核队列以 HTTP 暴露，把 ReviewGate 实现换成
调用 REVIEW_QUEUE_API_BASE_URL 指向的服务即可。
"""
from __future__ import annotations

import enum

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import IpOutputReviewItem


class ReviewStatus(str, enum.Enum):
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"


class RenderMode(str, enum.Enum):
    """正式版 / 草稿预览版。"""

    FINAL = "final"
    DRAFT = "draft"


class ReviewGate:
    """按 version_id 查复核状态。"""

    def __init__(self, session: Session):
        self._session = session

    def status_of(self, version_id) -> ReviewStatus:
        stmt = select(IpOutputReviewItem.status).where(
            IpOutputReviewItem.version_id == version_id,
            IpOutputReviewItem.deleted_at.is_(None),
        ).order_by(IpOutputReviewItem.created_at.desc())
        row = self._session.execute(stmt).first()
        if row is None:
            return ReviewStatus.PENDING
        try:
            return ReviewStatus(row[0])
        except ValueError:
            return ReviewStatus.PENDING

    def resolve_mode(self, version_id) -> RenderMode:
        """approved → 正式版；其它 → 草稿预览版（带水印）。"""
        if self.status_of(version_id) is ReviewStatus.APPROVED:
            return RenderMode.FINAL
        return RenderMode.DRAFT
