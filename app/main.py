"""FastAPI 应用入口。"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .api.objects import router as objects_router
from .api.quote_cards import router as quote_cards_router
from .config import Settings, load_settings
from . import db
from .db import get_session, init_engine
from .errors import QuoteCardError
from .services.renderer import QuoteCardRenderer
from .services.storage import (
    LocalFileObjectStorage,
    ObjectStorage,
    SignedUrlSigner,
    build_signed_url,
)
from .services.templates import TemplateRegistry


class AppContainer:
    """把配置、存储、模板、渲染器装配在一起。"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.templates = TemplateRegistry(settings.template_config_path)
        self.renderer = QuoteCardRenderer(settings)
        self.storage: ObjectStorage = LocalFileObjectStorage(settings.object_storage_root)
        self.signer = SignedUrlSigner(settings.signing_secret, settings.signed_url_ttl_seconds)

    def build_object_key(self, *, org_id, version_id, template_id: str, mode: str) -> str:
        """对象键：quote-cards/{org}/{date}/{version}-{template}-{mode}.png"""
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"quote-cards/{org_id}/{day}/{version_id}-{template_id}-{mode}.png"

    def build_signed_url(self, key: str, expires_at: int, signature: str) -> str:
        base = self.settings.public_base_url
        path = "/api/ip/quote-cards/objects/{key}"
        return build_signed_url(base, path, key, expires_at, signature)

    def record_render(self, session, **kwargs) -> None:
        """把渲染记录写进 ip_quote_card_renders（与版本 content 同一事务）。"""
        from .models import IpQuoteCardRender

        session.add(IpQuoteCardRender(**kwargs))


def create_app(settings: Settings | None = None) -> FastAPI:
    """构造应用（便于测试注入配置）。"""
    settings = settings or load_settings()
    init_engine(settings)
    container = AppContainer(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container
        yield

    app = FastAPI(
        title="会员空间平台 · 金句卡图片渲染服务",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.container = container
    app.include_router(quote_cards_router)
    app.include_router(objects_router)

    @app.exception_handler(QuoteCardError)
    async def handle_quote_card_error(request: Request, exc: QuoteCardError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "detail": exc.detail},
        )

    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "service": "quote-card-renderer", "version": "1.0.0"}

    @app.get("/api/ip/quote-cards/fixture")
    def list_fixture_cases():
        """列出可直接调用的渲染用例（自检辅助接口，种子数据存在时才有内容）。"""
        from sqlalchemy import select

        from .models import IpOutput, IpOutputVersion

        session = db.SessionLocal()
        cases = []
        try:
            for version in session.execute(select(IpOutputVersion)).scalars().all():
                output = session.get(IpOutput, version.output_id)
                if output is None:
                    continue
                cases.append({
                    "output_id": str(output.id),
                    "version_id": str(version.id),
                    "quote_text": version.quote_text,
                })
        finally:
            session.close()
        return {"cases": cases}
    @app.get("/api/ip/quote-cards/templates")
    def list_templates():
        """列出模板与尺寸（自检辅助接口）。"""
        return [
            {"template_id": tid, "width": container.templates.get(tid).width, "height": container.templates.get(tid).height}
            for tid in container.templates.ids()
        ]

    return app


_app: FastAPI | None = None


def get_app() -> FastAPI:
    """应用工厂（给 uvicorn --factory 用）。"""
    global _app
    if _app is None:
        _app = create_app()
    return _app
