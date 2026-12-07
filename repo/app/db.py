"""数据库引擎与会话。SQLAlchemy 2.0 风格。"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings

engine = None
SessionLocal = None


def init_engine(settings: Settings | str):
    """按配置创建引擎（幂等）。接受 Settings 或 URL 字符串。"""
    global engine, SessionLocal
    if engine is not None:
        return engine
    url = settings.database_url if isinstance(settings, Settings) else str(settings)
    engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        future=True,
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    return engine


def get_session() -> Iterator[Session]:
    """FastAPI 依赖：每请求一个会话。"""
    if SessionLocal is None:
        raise RuntimeError("引擎尚未初始化，请先调用 init_engine")
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
