"""AC1：4 模板 × 3 行数 = 12 张，尺寸与模板一致。"""
from __future__ import annotations

import io

import pytest
from PIL import Image

from app.services.templates import TEMPLATE_IDS

LINE_SAMPLES = (
    (1, "把复杂留给自己。"),
    (2, "把简单留给客户，把复杂留给自己。"),
    (3, "客户的沉默不是认可，它往往只是说明：你还没有给出一个值得对方立刻换掉你的理由。"),
)


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
@pytest.mark.parametrize("expected_lines,text", LINE_SAMPLES)
def test_模板尺寸与行数一致(renderer, registry, template_id, expected_lines, text):
    template = registry.get(template_id)
    result = renderer.render(
        template=template,
        quote_text=text,
        speaker_name="林一舟",
        speaker_title="运营合伙人（虚构）",
        program_ref="show-alpha",
        output_id="test-output",
        mode="final",
    )
    assert result.width == template.width
    assert result.height == template.height
    assert result.line_count == expected_lines, result.lines
    with Image.open(io.BytesIO(result.png_bytes)) as img:
        assert img.size == (template.width, template.height), img.size
        assert img.format == "PNG"


def test_一共十二张样例(renderer, registry):
    """4 模板 × 3 行数 = 12。"""
    produced = 0
    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        for expected_lines, text in LINE_SAMPLES:
            result = renderer.render(
                template=template,
                quote_text=text,
                speaker_name="林一舟",
                speaker_title="运营合伙人（虚构）",
                program_ref="show-alpha",
                output_id="test-output",
                mode="final",
            )
            with Image.open(io.BytesIO(result.png_bytes)) as img:
                assert img.size == (template.width, template.height)
            assert result.line_count == expected_lines
            produced += 1
    assert produced == 12, produced


def test_四个模板尺寸与画幅():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    raw = json.loads((root / "app" / "templates" / "quote_cards.json").read_text(encoding="utf-8"))
    sizes = {k: (v["width"], v["height"]) for k, v in raw["templates"].items()}
    assert sizes["vertical_light"] == (1080, 1440)
    assert sizes["vertical_dark"] == (1080, 1440)
    assert sizes["square_light"] == (1080, 1080)
    assert sizes["square_dark"] == (1080, 1080)
