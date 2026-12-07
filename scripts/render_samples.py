#!/usr/bin/env python
"""生成 12 张虚构样例金句卡（AC1）+ 4 张草稿水印版，并断言尺寸。

用法：python scripts/render_samples.py [--out docs/samples] [--draft]

产出构成（脚本开头会打印清楚，避免误读）：
  final_total = 12  = 4 个模板 × 3 种行数  —— 这 12 张就是 AC1 的数目
  draft_total =  4  = 4 个模板 × 1 种草稿预览版（带斜铺「草稿」水印）
  total        = 16 = 12 final + 4 draft

每张的像素尺寸必须与模板参数一致（脚本硬断言，失败即非零退出码）；
final_total 必须恰为 12，否则同样非零退出。
本脚本不连数据库、不发任何网络请求。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from app.config import load_settings  # noqa: E402
from app.services.renderer import QuoteCardRenderer  # noqa: E402
from app.services.templates import TEMPLATE_IDS, TemplateRegistry  # noqa: E402

# AC1 要求的数目：4 模板 × 3 行数 = 12 张正式版
EXPECTED_FINAL_TOTAL = 12
# 草稿预览版：4 模板 × 1 = 4 张（不计入 AC1 的 12 张）
EXPECTED_DRAFT_TOTAL = 4

# 4 模板 × 3 行数 = 12 张；文案全部虚构。
LINE_SAMPLES = (
    (1, "把复杂留给自己。", "林一舟", "运营合伙人（虚构）", "show-alpha"),
    (2, "把简单留给客户，把复杂留给自己。", "沈未央", "产业研究主管（虚构）", "show-alpha"),
    (3, "客户的沉默不是认可，它往往只是说明：你还没有给出一个值得对方立刻换掉你的理由。", "顾北桥", "招商负责人（虚构）", "show-beta"),
)


def build_settings():
    """样例脚本只需要字体与模板，不连数据库。"""
    os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused/unused")
    os.environ.setdefault("QUOTE_CARD_SIGNING_SECRET", "sample-only-secret")
    os.environ.setdefault("SHOW_PAGE_BASE_URL", "https://example.invalid/show")
    return load_settings()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs" / "samples"))
    parser.add_argument("--draft", action="store_true", help="额外生成带「草稿」水印的草稿版样例")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    settings = build_settings()
    registry = TemplateRegistry(settings.template_config_path)
    renderer = QuoteCardRenderer(settings)

    failures = []
    final_rows = []
    draft_rows = []
    final_total = 0
    draft_total = 0

    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        for expected_lines, text, name, title, program_ref in LINE_SAMPLES:
            result = renderer.render(
                template=template,
                quote_text=text,
                speaker_name=name,
                speaker_title=title,
                program_ref=program_ref,
                output_id="sample-output",
                mode="final",
            )
            filename = "%s-lines%d.png" % (template_id, expected_lines)
            target = out_dir / filename
            target.write_bytes(result.png_bytes)

            with Image.open(target) as img:
                actual = img.size
            expected_size = (template.width, template.height)
            ok_size = actual == expected_size
            ok_lines = result.line_count == expected_lines
            final_total += 1
            status = "OK" if (ok_size and ok_lines) else "FAIL"
            if not (ok_size and ok_lines):
                failures.append(
                    "%s: size %s != %s or lines %d != %d"
                    % (filename, actual, expected_size, result.line_count, expected_lines),
                )
            final_rows.append(
                "%s %s size=%dx%d expected=%dx%d lines=%d font_size=%d bytes=%d"
                % (status, filename, actual[0], actual[1], expected_size[0], expected_size[1], result.line_count, result.font_size, len(result.png_bytes)),
            )

    if args.draft:
        for template_id in TEMPLATE_IDS:
            template = registry.get(template_id)
            result = renderer.render(
                template=template,
                quote_text="先跑通，再放大。",
                speaker_name="方寸",
                speaker_title="产品负责人（虚构）",
                program_ref="show-beta",
                output_id="sample-output",
                mode="draft",
            )
            filename = "%s-draft-watermark.png" % template_id
            target = out_dir / filename
            target.write_bytes(result.png_bytes)
            with Image.open(target) as img:
                actual = img.size
            expected_size = (template.width, template.height)
            ok = actual == expected_size
            draft_total += 1
            if not ok:
                failures.append("%s: size %s != %s" % (filename, actual, expected_size))
            draft_rows.append(
                "%s %s size=%dx%d expected=%dx%d mode=draft bytes=%d"
                % ("OK" if ok else "FAIL", filename, actual[0], actual[1], expected_size[0], expected_size[1], len(result.png_bytes)),
            )

    # 先把数目讲清楚：AC1 的 12 张是 final_total，draft 的 4 张单独计。
    print("templates: %d  line_variants: %d" % (len(TEMPLATE_IDS), len(LINE_SAMPLES)))
    print("final_total=%d  (AC1 的金句卡数目 = %d 模板 × %d 行数)" % (final_total, len(TEMPLATE_IDS), len(LINE_SAMPLES)))
    print("draft_total=%d  (草稿水印预览版，不计入 AC1 的 %d 张)" % (draft_total, EXPECTED_FINAL_TOTAL))
    print("total=%d  (= final_total %d + draft_total %d)" % (final_total + draft_total, final_total, draft_total))
    print("-- 正式版（AC1 的 %d 张）--" % final_total)
    for row in final_rows:
        print("  " + row)
    if draft_rows:
        print("-- 草稿水印版（%d 张）--" % draft_total)
        for row in draft_rows:
            print("  " + row)

    if failures:
        print("FAILED %d 项:" % len(failures), file=sys.stderr)
        for item in failures:
            print("  - " + item, file=sys.stderr)
        return 1
    if final_total != EXPECTED_FINAL_TOTAL:
        print(
            "FAILED: final_total=%d，AC1 要求恰为 %d 张（%d 模板 × %d 行数）"
            % (final_total, EXPECTED_FINAL_TOTAL, len(TEMPLATE_IDS), len(LINE_SAMPLES)),
            file=sys.stderr,
        )
        return 1
    if draft_rows and draft_total != EXPECTED_DRAFT_TOTAL:
        print(
            "FAILED: draft_total=%d，预期 %d 张" % (draft_total, EXPECTED_DRAFT_TOTAL),
            file=sys.stderr,
        )
        return 1
    print("ALL ASSERTIONS PASSED: 正式版恰为 %d 张且每张尺寸与模板参数一致" % EXPECTED_FINAL_TOTAL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
