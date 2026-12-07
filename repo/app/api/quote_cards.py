"""金句卡渲染接口。

POST /api/ip/outputs/{output_id}/quote-cards/render
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import IpOutput, IpOutputVersion
from ..schemas import RenderQuoteCardRequest, RenderQuoteCardResponse
from ..services.review_gate import ReviewGate, RenderMode
from ..services.renderer import QuoteCardRenderer
from ..services.storage import SignedUrlSigner, StorageError
from ..services.templates import TemplateRegistry

router = APIRouter(prefix="/api/ip/outputs", tags=["quote-cards"])


def _uuid(value: str, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError) as exc:
        raise StorageError(f"{field} 不是合法 UUID") from exc


def _container(request: Request):
    return request.app.state.container


@router.post("/{output_id}/quote-cards/render", response_model=RenderQuoteCardResponse)
def render_quote_card(
    output_id: str,
    payload: RenderQuoteCardRequest,
    request: Request,
    session: Session = Depends(get_session),
) -> RenderQuoteCardResponse:
    """渲染一张金句卡并返回 1 小时有效的签名链接。"""
    container = _container(request)
    registry: TemplateRegistry = container.templates
    renderer: QuoteCardRenderer = container.renderer
    storage = container.storage
    signer: SignedUrlSigner = container.signer

    template = registry.get(payload.template_id)
    out_uuid = _uuid(output_id, "output_id")
    version_uuid = _uuid(payload.version_id, "version_id")

    output = session.get(IpOutput, out_uuid)
    if output is None or output.deleted_at is not None:
        from ..errors import OutputNotFoundError

        raise OutputNotFoundError(f"输出条目不存在：{output_id}")

    version = session.get(IpOutputVersion, version_uuid)
    if version is None or version.deleted_at is not None:
        from ..errors import VersionNotFoundError

        raise VersionNotFoundError(f"金句版本不存在：{payload.version_id}")
    if version.output_id != out_uuid:
        from ..errors import VersionNotFoundError

        raise VersionNotFoundError("金句版本不属于该输出条目")

    mode = ReviewGate(session).resolve_mode(version.id)
    status_value = "approved" if mode is RenderMode.FINAL else "pending"

    result = renderer.render(
        template=template,
        quote_text=version.quote_text,
        speaker_name=payload.speaker_name,
        speaker_title=payload.speaker_title,
        program_ref=output.program_ref,
        output_id=str(output.id),
        mode=mode.value,
    )

    image_key = container.build_object_key(
        org_id=output.org_id,
        version_id=version.id,
        template_id=template.template_id,
        mode=mode.value,
    )
    storage.put(image_key, result.png_bytes, "image/png")

    expires_at_ts, signature = signer.sign(image_key)
    image_url = container.build_signed_url(image_key, expires_at_ts, signature)

    content = dict(version.content or {})
    content["image_key"] = image_key
    content["template_id"] = template.template_id
    content["mode"] = mode.value
    content["width"] = result.width
    content["height"] = result.height
    content["line_count"] = result.line_count
    version.content = content
    version.updated_at = datetime.now(timezone.utc)
    session.add(version)

    container.record_render(
        session,
        org_id=output.org_id,
        site_id=output.site_id,
        output_id=output.id,
        version_id=version.id,
        template_id=template.template_id,
        mode=mode.value,
        image_key=image_key,
        width=result.width,
        height=result.height,
        line_count=result.line_count,
        expires_at=datetime.fromtimestamp(expires_at_ts, tz=timezone.utc),
    )
    session.commit()

    return RenderQuoteCardResponse(
        output_id=str(output.id),
        version_id=str(version.id),
        template_id=template.template_id,
        mode=mode.value,
        image_key=image_key,
        image_url=image_url,
        expires_at=datetime.fromtimestamp(expires_at_ts, tz=timezone.utc).isoformat(),
        width=result.width,
        height=result.height,
        line_count=result.line_count,
        font_size=result.font_size,
        lines=list(result.lines),
        show_page_url=result.show_page_url,
        review_status=status_value,
    )


@router.get("/{output_id}/quote-cards/renders")
def list_renders(output_id: str, request: Request, session: Session = Depends(get_session)):
    """列出该输出条目下的渲染记录（自检辅助接口）。"""
    from ..models import IpQuoteCardRender

    out_uuid = _uuid(output_id, "output_id")
    rows = session.execute(
        select(IpQuoteCardRender).where(
            IpQuoteCardRender.output_id == out_uuid,
            IpQuoteCardRender.deleted_at.is_(None),
        ).order_by(IpQuoteCardRender.created_at)
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "template_id": r.template_id,
                "mode": r.mode,
                "image_key": r.image_key,
                "width": r.width,
                "height": r.height,
                "line_count": r.line_count,
                "expires_at": r.expires_at.isoformat(),
            }
            for r in rows
        ]
    }
