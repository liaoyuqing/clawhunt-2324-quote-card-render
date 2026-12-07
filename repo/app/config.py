"""运行配置：全部来自环境变量，不在代码里硬编码任何地址或密钥。"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(RuntimeError):
    """配置缺失或非法。"""


def _get(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _get_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value.strip())
    except ValueError as exc:
        raise ConfigError(f"环境变量 {name} 必须为整数") from exc


@dataclass(frozen=True)
class Settings:
    """一份不可变配置快照。"""

    database_url: str
    object_storage_root: str
    signing_secret: str
    signed_url_ttl_seconds: int
    show_page_base_url: str
    public_base_url: str
    font_regular_path: str
    font_bold_path: str
    template_config_path: str
    storage_backend: str
    review_queue_api_base_url: str | None

    @property
    def local_storage(self) -> bool:
        return self.storage_backend == "local"


def load_database_url() -> str:
    """只取数据库 URL（给只连库的脚本用）。"""
    database_url = _get("DATABASE_URL")
    if not database_url:
        raise ConfigError("缺少环境变量 DATABASE_URL")
    return database_url


def load_settings() -> Settings:
    """从环境变量装载配置。缺关键项直接抛错，避免带着半成品启动。"""
    database_url = _get("DATABASE_URL")
    if not database_url:
        raise ConfigError("缺少环境变量 DATABASE_URL")
    signing_secret = _get("QUOTE_CARD_SIGNING_SECRET")
    if not signing_secret:
        raise ConfigError("缺少环境变量 QUOTE_CARD_SIGNING_SECRET")
    show_page_base_url = _get("SHOW_PAGE_BASE_URL")
    if not show_page_base_url:
        raise ConfigError("缺少环境变量 SHOW_PAGE_BASE_URL（二维码指向的节目页地址前缀）")

    root = Path(__file__).resolve().parent.parent
    fonts_dir = Path(_get("QUOTE_CARD_FONTS_DIR") or (root / "assets" / "fonts"))
    return Settings(
        database_url=database_url,
        object_storage_root=_get("OBJECT_STORAGE_ROOT") or str(root / "var" / "objects"),
        signing_secret=signing_secret,
        signed_url_ttl_seconds=_get_int("QUOTE_CARD_URL_TTL_SECONDS", 3600),
        show_page_base_url=show_page_base_url.rstrip("/"),
        public_base_url=(_get("PUBLIC_BASE_URL") or "").rstrip("/"),
        font_regular_path=_get("QUOTE_CARD_FONT_REGULAR") or str(fonts_dir / "NotoSansSC-Regular.otf"),
        font_bold_path=_get("QUOTE_CARD_FONT_BOLD") or str(fonts_dir / "NotoSansSC-Bold.otf"),
        template_config_path=_get("QUOTE_CARD_TEMPLATE_CONFIG") or str(root / "app" / "templates" / "quote_cards.json"),
        storage_backend=_get("OBJECT_STORAGE_BACKEND") or "local",
        review_queue_api_base_url=_get("REVIEW_QUEUE_API_BASE_URL"),
    )
