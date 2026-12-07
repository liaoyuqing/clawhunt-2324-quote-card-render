"""请求 / 响应模型。"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RenderQuoteCardRequest(BaseModel):
    """渲染请求体。"""

    version_id: str = Field(..., description="金句版本 ID（ip_output_versions.id）")
    template_id: str = Field(..., description="模板 ID：vertical_light / vertical_dark / square_light / square_dark")
    speaker_name: str = Field(..., min_length=1, max_length=64, description="说话人显示名")
    speaker_title: str = Field(..., min_length=1, max_length=64, description="说话人身份短语")
    output_id: str | None = Field(None, description="可选：显式指定输出条目 ID；缺省时按 version_id 反查")


class RenderQuoteCardResponse(BaseModel):
    """渲染响应体。"""

    output_id: str
    version_id: str
    template_id: str
    mode: str = Field(..., description="final=正式版；draft=草稿预览版（带水印）")
    image_key: str
    image_url: str = Field(..., description="1 小时有效签名链接")
    expires_at: str
    width: int
    height: int
    line_count: int
    font_size: int
    lines: list[str]
    show_page_url: str
    review_status: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    detail: dict[str, Any] = Field(default_factory=dict)
