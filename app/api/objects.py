"""按签名链接取图。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

router = APIRouter(prefix="/api/ip/quote-cards", tags=["quote-card-objects"])


@router.get("/objects/{key:path}")
def get_signed_object(
    key: str,
    request: Request,
    expires_at: int = Query(...),
    signature: str = Query(...),
):
    """按签名链接取图。签名不合法或过期一律拒绝。"""
    container = request.app.state.container
    container.signer.verify(key, expires_at, signature)
    data = container.storage.get(key)
    return Response(
        content=data,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=3600"},
    )
