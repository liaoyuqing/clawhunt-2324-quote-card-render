#!/usr/bin/env python
"""断网取证：封死 socket 后渲染 4 个模板，统计对外连接次数。

用法：python scripts/check_offline.py

做法：
1. monkeypatch socket.socket / socket.create_connection / socket.getaddrinfo，
   任何一次调用都会被记录并抛错；
2. 依次渲染 4 个模板（正式版 + 草稿版）；
3. 全部成功且对外连接次数为 0 才算通过。
"""
from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.services.templates import TEMPLATE_IDS  # noqa: E402

CALLS: list[str] = []


class NetworkBlocked(RuntimeError):
    """断网断言失败。"""


def _install_guard() -> None:
    real_socket = socket.socket
    real_connect = socket.create_connection
    real_getaddrinfo = socket.getaddrinfo

    def guarded_socket(*args, **kwargs):
        CALLS.append("socket.socket")
        raise NetworkBlocked("渲染期间不允许发起任何网络连接")

    def guarded_connect(*args, **kwargs):
        CALLS.append("socket.create_connection")
        raise NetworkBlocked("渲染期间不允许发起任何网络连接")

    def guarded_getaddrinfo(*args, **kwargs):
        CALLS.append("socket.getaddrinfo")
        raise NetworkBlocked("渲染期间不允许发起任何 DNS 解析")

    socket.socket = guarded_socket  # type: ignore[assignment]
    socket.create_connection = guarded_connect  # type: ignore[assignment]
    socket.getaddrinfo = guarded_getaddrinfo  # type: ignore[assignment]
    # 还原原始引用，供结束时清理
    globals()["_REAL"] = (real_socket, real_connect, real_getaddrinfo)


def _restore() -> None:
    real_socket, real_connect, real_getaddrinfo = globals().get("_REAL", (None, None, None))
    if real_socket is not None:
        socket.socket = real_socket  # type: ignore[assignment]
    if real_connect is not None:
        socket.create_connection = real_connect  # type: ignore[assignment]
    if real_getaddrinfo is not None:
        socket.getaddrinfo = real_getaddrinfo  # type: ignore[assignment]


def main() -> int:
    os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused/unused")
    os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "offline-check-secret")
    os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")

    from app.config import load_settings
    from app.services.renderer import QuoteCardRenderer
    from app.services.templates import TemplateRegistry

    settings = load_settings()
    registry = TemplateRegistry(settings.template_config_path)
    renderer = QuoteCardRenderer(settings)

    _install_guard()
    rendered = 0
    try:
        for template_id in TEMPLATE_IDS:
            template = registry.get(template_id)
            for mode in ("final", "draft"):
                result = renderer.render(
                    template=template,
                    quote_text="把简单留给客户，把复杂留给自己。",
                    speaker_name="沈未央",
                    speaker_title="产业研究主管（虚构）",
                    program_ref="show-alpha",
                    output_id="offline-check",
                    mode=mode,
                )
                assert result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
                rendered += 1
                print("rendered %-14s mode=%-5s %dx%d bytes=%d" % (template_id, mode, result.width, result.height, len(result.png_bytes)))
    except NetworkBlocked as exc:
        print("FAILED: 渲染期间发生了对外连接 -> %s" % exc, file=sys.stderr)
        print("calls: %r" % CALLS, file=sys.stderr)
        return 1
    finally:
        _restore()

    print("rendered_total=%d" % rendered)
    print("outbound_socket_calls=%d" % len(CALLS))
    if CALLS:
        print("calls: %r" % CALLS, file=sys.stderr)
        return 1
    print("PASS: 断网（socket 全封）下渲染成功，对外网络请求 0 次")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
