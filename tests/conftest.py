"""pytest 夹具。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def settings():
    """只用于渲染的配置：不连数据库。"""
    os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused/unused")
    os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "test-only-secret")
    os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")
    from app.config import load_settings

    return load_settings()


@pytest.fixture(scope="session")
def registry(settings):
    from app.services.templates import TemplateRegistry

    return TemplateRegistry(settings.template_config_path)


@pytest.fixture(scope="session")
def renderer(settings):
    from app.services.renderer import QuoteCardRenderer

    return QuoteCardRenderer(settings)
