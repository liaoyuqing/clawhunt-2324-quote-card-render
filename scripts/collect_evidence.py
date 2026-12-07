#!/usr/bin/env python
"""AC1/AC2 取证：逐张列出样例图尺寸 + 水印机器可读探测 + 422 失败长相。

用法：python scripts/collect_evidence.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused/unused")
os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "evidence-secret")
os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")

from PIL import Image  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.errors import TextTooLongError  # noqa: E402
from app.services.renderer import QuoteCardRenderer  # noqa: E402
from app.services.templates import TEMPLATE_IDS, TemplateRegistry  # noqa: E402
from app.services.watermark_probe import probe_watermark  # noqa: E402

from scripts.render_samples import (  # noqa: E402
    EXPECTED_DRAFT_TOTAL,
    EXPECTED_FINAL_TOTAL,
    LINE_SAMPLES,
)
SAMPLES = ROOT / "docs" / "samples"


def main() -> int:
    settings = load_settings()
    registry = TemplateRegistry(settings.template_config_path)
    renderer = QuoteCardRenderer(settings)

    print("=== AC1: 12 张样例图尺寸（与模板参数比对）===")
    print("  口径: AC1 统计的是 12 张正式版（4 模板 × 3 行数）；草稿水印版另计 4 张，不计入这 12 张")
    rows = []
    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        for expected_lines in (1, 2, 3):
            path = SAMPLES / ("%s-lines%d.png" % (template_id, expected_lines))
            with Image.open(path) as img:
                actual = img.size
            ok = actual == (template.width, template.height)
            rows.append({
                "file": path.name,
                "actual": list(actual),
                "expected": [template.width, template.height],
                "match": ok,
                "bytes": path.stat().st_size,
            })
            print("  %-6s %-34s actual=%dx%d expected=%dx%d bytes=%d" % (
                "OK" if ok else "FAIL", path.name, actual[0], actual[1], template.width, template.height, path.stat().st_size))
    total = len(rows)
    matched = sum(1 for r in rows if r["match"])
    print("  total=%d matched=%d" % (total, matched))
    # AC1 要求的数目：4 模板 × 3 行数 = 12 张正式版，缺一张或多一张都要非零退出。
    if total != EXPECTED_FINAL_TOTAL:
        print(
            "FAILED: AC1 正式版张数 %d != %d（%d 模板 × %d 行数）"
            % (total, EXPECTED_FINAL_TOTAL, len(TEMPLATE_IDS), len(LINE_SAMPLES)),
            file=sys.stderr,
        )
        return 1
    if matched != EXPECTED_FINAL_TOTAL:
        print(
            "FAILED: AC1 尺寸匹配 %d != %d" % (matched, EXPECTED_FINAL_TOTAL),
            file=sys.stderr,
        )
        return 1
    print("  ASSERT OK: final_total=%d == %d（AC1 的 12 张，全部尺寸与模板一致）"
          % (total, EXPECTED_FINAL_TOTAL))

    print("")
    print("=== AC2: 草稿水印机器可读探测（正式版 vs 草稿版逐像素比较）===")
    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        kwargs = dict(
            template=template,
            quote_text="先跑通，再放大。",
            speaker_name="方寸",
            speaker_title="产品负责人（虚构）",
            program_ref="show-beta",
            output_id="evidence-output",
        )
        final = renderer.render(mode="final", **kwargs)
        draft = renderer.render(mode="draft", **kwargs)
        probe = probe_watermark(final.png_bytes, draft.png_bytes)
        same = probe_watermark(final.png_bytes, final.png_bytes)
        print("  %-14s %s | %s" % (template_id, probe.note, "反向对照(正式版x2) has_watermark=%s" % same.has_watermark))
        assert probe.has_watermark, probe.note
        assert not same.has_watermark, same.note

    print("")
    print("=== AC3: 排不下 3 行 -> 422 TEXT_TOO_LONG 失败长相 ===")
    too_long = (
        "当一个团队把内部流程的复杂度当成能力，把每一次返工都解释成客户理解成本的时候，"
        "他们往往会在下一轮增长到来之前先耗尽自己的现金流和信任；而真正有效的做法，"
        "恰恰是把那些看不见的重复劳动交给系统去消化，让人重新回到最有价值的那部分判断上来。"
    )
    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        try:
            renderer.render(
                template=template,
                quote_text=too_long,
                speaker_name="温叙",
                speaker_title="交付负责人（虚构）",
                program_ref="show-gamma",
                output_id="evidence-output",
                mode="final",
            )
            print("  %-14s FAIL: 应该抛 TEXT_TOO_LONG 却成功了" % template_id)
            return 1
        except TextTooLongError as exc:
            print("  %-14s HTTP=%d code=%s required_lines=%d text_length=%d" % (
                template_id, exc.status_code, exc.code, exc.detail["required_lines"], exc.detail["text_length"]))
            print("      message=%s" % exc.message)

    print("")
    print("=== 汇总 ===")
    print(json.dumps({"ac1_total": total, "ac1_matched": matched, "ac2": "4/4 templates watermark detected", "ac3": "4/4 templates 422 TEXT_TOO_LONG"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
