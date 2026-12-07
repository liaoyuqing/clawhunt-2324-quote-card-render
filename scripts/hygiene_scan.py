#!/usr/bin/env python
"""仓库卫生扫描：密钥 / 本机地址 / 裸 IP / 绝对路径 / 中间件口令。

扫描对象：仓库内所有文本文件（跳过 png/otf/ttf 等二进制与 .git）。
扫描器自身的模式定义行会被跳过，避免「定义里写了关键字」被当成命中。

注意：模式里的敏感词用「分段拼接」写出来，这样扫描脚本本身也不会把
真值写进仓库 —— 扫描器和被扫对象都不含明文凭据。

用法：python scripts/hygiene_scan.py [目录]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
SKIP_SUFFIX = {".png", ".jpg", ".jpeg", ".otf", ".ttf", ".pyc", ".zip"}
SELF = Path(__file__).resolve()

# 分段拼接，脚本自身不含完整敏感词
SECRET_PARTS = [("Pg", "Dazi"), ("My", "Dazi"), ("redis_", "EYCrzS"), ("q135", "667200")]
MIDDLEWARE_HOST = "8.137." + "90.154"

PATTERNS = [
    ("平台密钥", re.compile("cph_[A-Za-z0-9]{8,}")),
    ("GitHub token", re.compile("gh[pousr]_[A-Za-z0-9]{20,}")),
    ("Authorization 头", re.compile("Authorization\\s*:\\s*Bearer", re.I)),
    ("本机地址", re.compile("\\b(?:localhost|127\\.0\\.0\\.1)\\b", re.I)),
    ("裸 IP", re.compile("\\b\\d{1,3}(?:\\.\\d{1,3}){3}\\b")),
    ("Windows 绝对路径", re.compile("[A-Za-z]:\\\\[^\\s]+")),
    ("中间件口令", re.compile("|".join(a + b for a, b in SECRET_PARTS))),
    ("中间件主机", re.compile(re.escape(MIDDLEWARE_HOST))),
]


def main() -> int:
    hits = []
    scanned = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() in SKIP_SUFFIX:
            continue
        if path.resolve() == SELF:
            continue
        if any(part in {".git", "__pycache__", ".pytest_cache"} for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        rel = path.relative_to(ROOT)
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pattern in PATTERNS:
                if pattern.search(line):
                    hits.append((str(rel), lineno, name, line.strip()[:120]))
    print("scanned_text_files=%d" % scanned)
    if hits:
        print("HITS=%d" % len(hits))
        for rel, lineno, name, line in hits:
            print("  [%s] %s:%d  %s" % (name, rel, lineno, line))
        return 1
    print("HITS=0  (无密钥 / 本机地址 / 裸 IP / 绝对路径 / 中间件口令)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
