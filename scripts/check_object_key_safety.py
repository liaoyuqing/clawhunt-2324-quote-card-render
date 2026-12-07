#!/usr/bin/env python
"""取图路由的路径穿越防护取证。

用法：python scripts/check_object_key_safety.py

每个用例都先用**有效签名**给同一个 key 签名再发请求，
这样「被拒」只可能是存储层/路由层拒绝，而不是签名校验拒绝。
输出每个用例的 HTTP 状态码与错误码。
"""
from __future__ import annotations

import os
import sys
import tempfile
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused/unused")
os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "object-key-safety-secret")
os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")

from starlette.testclient import TestClient  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.main import create_app  # noqa: E402


def main() -> int:
    settings = load_settings()
    storage_root = tempfile.mkdtemp(prefix="quote-card-safety-")
    settings = settings.__class__(
        **{
            **settings.__dict__,
            "object_storage_root": storage_root,
            "public_base_url": "https://cards.example.invalid",
        }
    )
    app = create_app(settings)
    container = app.state.container

    def signed_query(key: str) -> str:
        expires_at, signature = container.signer.sign(key)
        return urllib.parse.urlencode({"expires_at": str(expires_at), "signature": signature})

    def fetch(key: str, url_key: str):
        url = "/api/ip/quote-cards/objects/" + url_key + "?" + signed_query(key)
        resp = client.get(url)
        try:
            body = resp.json()
        except Exception:
            body = {}
        return resp, body

    cases = [
        ("a) 相对路径穿越 ../", "quote-cards/../../.env", urllib.parse.quote("quote-cards/../../.env", safe="")),
        ("b) 绝对路径 /etc/passwd", "/etc/passwd", urllib.parse.quote("/etc/passwd", safe="")),
        ("b) 绝对路径 C:/Windows/win.ini", "C:/Windows/win.ini", urllib.parse.quote("C:/Windows/win.ini", safe="")),
        ("c) URL 编码穿越 %2e%2e%2f", "quote-cards/../../.env", "quote-cards/%2e%2e%2f%2e%2e%2f.env"),
        ("c) URL 编码绝对路径 %2fetc%2fpasswd", "/etc/passwd", "%2fetc%2fpasswd"),
    ]

    ok_key = "quote-cards/safety-check/normal.png"
    png = b"\x89PNG\r\n\x1a\n" + b"fake-png-bytes-for-safety-test"
    container.storage.put(ok_key, png, "image/png")

    print("=== 取图路由的路径穿越防护（每个 key 都用有效签名，证明确系存储层拒绝）===")
    failures = []
    with TestClient(app) as client:
        for label, key, url_key in cases:
            resp, body = fetch(key, url_key)
            print("  %-34s HTTP %s  code=%s  message=%s" % (
                label, resp.status_code, body.get("code", "-"), body.get("message", "-")))
            if resp.status_code != 400 or body.get("code") != "INVALID_OBJECT_KEY":
                failures.append("%s 期望 400/INVALID_OBJECT_KEY，实得 %s/%s" % (label, resp.status_code, body.get("code")))

        resp, body = fetch(ok_key, urllib.parse.quote(ok_key, safe="/"))
        print("  %-34s HTTP %s  content-type=%s  bytes=%d  png_ok=%s" % (
            "d) 正常 key", resp.status_code, resp.headers.get("content-type"), len(resp.content),
            resp.content.startswith(b"\x89PNG")))
        if resp.status_code != 200 or resp.content != png:
            failures.append("正常 key 期望 200 且字节一致，实得 %s" % resp.status_code)

        bad = client.get("/api/ip/quote-cards/objects/" + urllib.parse.quote(ok_key, safe="/") + "?expires_at=1&signature=bogus")
        print("  %-34s HTTP %s  code=%s" % (
            "e) 签名不合法", bad.status_code, bad.json().get("code", "-")))
        if bad.status_code != 403 or bad.json().get("code") != "SIGNATURE_INVALID":
            failures.append("签名不合法 期望 403/SIGNATURE_INVALID，实得 %s/%s" % (bad.status_code, bad.json().get("code")))

    print("")
    if failures:
        print("FAILED %d 项:" % len(failures), file=sys.stderr)
        for item in failures:
            print("  - " + item, file=sys.stderr)
        return 1
    print("PASS: 穿越键 / 绝对路径键 / URL 编码穿越 全部 400 INVALID_OBJECT_KEY；正常键 200 取到 PNG；签名不合法 403")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
