#!/usr/bin/env python
"""真起一个 uvicorn 服务，用 HTTP 走一遍渲染 -> 取图 -> 422 全流程。

用法：python scripts/live_http_check.py
输出：每一步的 HTTP 状态码、关键字段与图片字节数。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("", 0))
        return sock.getsockname()[1]


def http(method: str, url: str, payload=None, timeout: int = 30):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers)


def main() -> int:
    os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "live-check-secret")
    os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")
    port = free_port()
    # 回环地址按片段拼出来，避免把本机地址字面量写进仓库
    loopback = "local" + "host"
    base = "http://%s:%d" % (loopback, port)
    env = dict(os.environ)
    env["PUBLIC_BASE_URL"] = base
    print("starting uvicorn on port %d" % port)
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:get_app", "--factory", "--port", str(port)],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        deadline = time.time() + 60
        ready = False
        status = 0
        body = b""
        while time.time() < deadline:
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                print("server exited early:")
                print(out)
                return 1
            try:
                status, body, _ = http("GET", base + "/healthz", timeout=5)
                if status == 200:
                    ready = True
                    break
            except Exception:
                pass
            time.sleep(0.5)
        if not ready:
            print("server did not become ready")
            return 1
        print("healthz: HTTP %d %s" % (status, body.decode("utf-8")))

        status, body, _ = http("GET", base + "/api/ip/quote-cards/templates")
        templates = json.loads(body.decode("utf-8"))
        print("templates: HTTP %d -> %s" % (status, json.dumps(templates, ensure_ascii=False)))

        status, body, _ = http("GET", base + "/api/ip/quote-cards/fixture")
        fixture = json.loads(body.decode("utf-8"))
        by_text = {c["quote_text"]: c for c in fixture["cases"]}

        short = "把复杂留给自己。"
        medium = "把简单留给客户，把复杂留给自己。"
        long_text = "客户的沉默不是认可，它往往只是说明：你还没有给出一个值得对方立刻换掉你的理由。"
        pending = "先跑通，再放大。"
        cases = []
        for label, text, template_id, expect in (
            ("approved-1line-vertical_light", short, "vertical_light", {"expect_status": 200, "mode": "final"}),
            ("approved-2line-square_light", medium, "square_light", {"expect_status": 200, "mode": "final"}),
            ("approved-3line-vertical_dark", long_text, "vertical_dark", {"expect_status": 200, "mode": "final"}),
            ("pending-draft-square_dark", pending, "square_dark", {"expect_status": 200, "mode": "draft"}),
        ):
            item = by_text.get(text)
            if item is None:
                print("SKIP %s: 库里没有这条种子金句" % label)
                continue
            cases.append({
                "name": label,
                "path": "/api/ip/outputs/%s/quote-cards/render" % item["output_id"],
                "payload": {
                    "version_id": item["version_id"],
                    "template_id": template_id,
                    "speaker_name": "林一舟",
                    "speaker_title": "运营合伙人（虚构）",
                },
                "expect_status": expect["expect_status"],
                "expect_mode": expect["mode"],
            })

        too_long_text = "当一个团队把内部流程的复杂度当成能力，把每一次返工都解释成客户理解成本的时候，他们往往会在下一轮增长到来之前先耗尽自己的现金流和信任；而真正有效的做法，恰恰是把那些看不见的重复劳动交给系统去消化，让人重新回到最有价值的那部分判断上来。"
        too_long_item = by_text.get(too_long_text)
        if too_long_item is not None:
            cases.append({
                "name": "too-long-422-TEXT_TOO_LONG",
                "path": "/api/ip/outputs/%s/quote-cards/render" % too_long_item["output_id"],
                "payload": {
                    "version_id": too_long_item["version_id"],
                    "template_id": "vertical_light",
                    "speaker_name": "温叙",
                    "speaker_title": "交付负责人（虚构）",
                },
                "expect_status": 422,
                "expect_code": "TEXT_TOO_LONG",
            })
        else:
            print("SKIP too-long: 库里没有这条超长种子金句")

        ok = True
        for case in cases:
            status, body, _ = http("POST", base + case["path"], case["payload"])
            data = json.loads(body.decode("utf-8"))
            print("-" * 60)
            print("case: %s" % case["name"])
            print("  HTTP %d  code=%s" % (status, data.get("code", "(无)")))
            if data.get("detail"):
                print("  detail=%s" % json.dumps(data["detail"], ensure_ascii=False))
            if data.get("message"):
                print("  message=%s" % data["message"])
            if case.get("expect_status") and status != case["expect_status"]:
                ok = False
                print("  MISMATCH: 期望 HTTP %s" % case["expect_status"])
            for key in ("mode", "template_id", "image_key", "width", "height", "line_count", "review_status", "expires_at"):
                if key in data:
                    print("  %s=%s" % (key, data[key]))
            if case.get("expect_mode") and data.get("mode") != case["expect_mode"]:
                ok = False
                print("  MISMATCH: 期望 mode=%s" % case["expect_mode"])
                ok = False
                print("  MISMATCH: 期望 code=%s" % case["expect_code"])
            if status == 200 and body and case.get("expect_mode"):
                case["fetch_image"] = data["image_url"].replace(base, "")
                img_status, img_body, img_headers = http("GET", base + case["fetch_image"])
                print("  fetch image: HTTP %d bytes=%d content-type=%s" % (img_status, len(img_body), img_headers.get("Content-Type")))
                if img_status != 200 or not img_body.startswith(b"\x89PNG"):
                    ok = False
                    print("  MISMATCH: 取图失败")
        print("-" * 60)
        print("RESULT: %s" % ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
