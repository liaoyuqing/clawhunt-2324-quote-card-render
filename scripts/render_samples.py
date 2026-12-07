#!/usr/bin/env python
"""生成 12 张虚构样例金句卡并断言尺寸。

用法：python scripts/render_samples.py [--out docs/samples] [--draft]

产出：4 个模板 × 3 种行数 = 12 张 PNG；
每张的像素尺寸必须与模板参数一致（脚本硬断言，失败即非零退出码）。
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
    produced = 0
    rows = []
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
            produced += 1
            status = "OK" if (ok_size and ok_lines) else "FAIL"
            if not (ok_size and ok_lines):
                failures.append(
                    "%s: size %s != %s or lines %d != %d"
                    % (filename, actual, expected_size, result.line_count, expected_lines),
                )
            rows.append(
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
            produced += 1
            if not ok:
                failures.append("%s: size %s != %s" % (filename, actual, expected_size))
            rows.append(
                "%s %s size=%dx%d expected=%dx%d mode=draft bytes=%d"
                % ("OK" if ok else "FAIL", filename, actual[0], actual[1], expected_size[0], expected_size[1], len(result.png_bytes)),
            )

    print("templates: %d  produced: %d" % (len(TEMPLATE_IDS), produced))
    for row in rows:
        print("  " + row)
    if failures:
        print("FAILED %d 项:" % len(failures), file=sys.stderr)
        for item in failures:
            print("  - " + item, file=sys.stderr)
        return 1
    print("ALL ASSERTIONS PASSED: 每张样例图的尺寸与模板参数一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
