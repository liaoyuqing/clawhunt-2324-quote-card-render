"""中文折行与避头尾规则。"""
from __future__ import annotations

import pytest

from app.services.fonts import load_font
from app.services.textwrap_cjk import (
    build_units,
    starts_with_forbidden,
    violates_kinsoku,
    wrap_text,
)


@pytest.fixture(scope="module")
def font_measure(settings):
    font = load_font(settings.font_regular_path, 48)

    def _measure(text: str) -> float:
        return font.getlength(text)

    return _measure


def test_闭合标点与前字粘连成单元():
    units = build_units("好。。")
    assert units == ["好。。"], units


def test_开启标点与后字粘连成单元():
    units = build_units("（甲）")
    assert units == ["（甲）"], units


def test_拉丁单词整词断行():
    units = build_units("hello world")
    assert units == ["hello", " ", "world"], units


def test_折行后没有一行以闭合标点开头():
    """需求里的「不在标点前换行」。"""
    text = "把简单留给客户。真正的专业，是把每次交付都当成第一次，不因为熟悉而放松标准。"
    lines = wrap_text(text, lambda t: len(t) * 48, 480)
    assert len(lines) > 1, lines
    bad = starts_with_forbidden(lines)
    assert bad == [], bad


def test_折行后没有一行以开启标点结尾():
    text = "（甲）核心结论：这批客户的复购来自可预期的交付节奏，而不是价格战。"
    lines = wrap_text(text, lambda t: len(t) * 48, 480)
    assert violates_kinsoku(lines) == [], violates_kinsoku(lines)


def test_多组文本都不违反避头尾():
    samples = [
        "把简单留给客户。真正的专业，是把每次交付都当成第一次，不因为熟悉而放松标准。",
        "客户说：这是一次非常及时、也来之不易的续约。",
        "他说：「我们不谈条件，只谈标准。」于是我们把标准写进了清单。",
        "第一，标准化；第二，可验证；第三，可交付。三件事都要落到纸面上。",
    ]
    for text in samples:
        for width in (320, 420, 520, 700):
            lines = wrap_text(text, lambda t: len(t) * 48, width)
            assert starts_with_forbidden(lines) == [], (text, width, lines)
            assert violates_kinsoku(lines) == [], (text, width, lines)


def test_长文本折出多行且每行不超宽(font_measure):
    text = "把简单留给客户。真正的专业，是把每次交付都当成第一次，不因为熟悉而放松标准。"
    lines = wrap_text(text, font_measure, 900)
    assert len(lines) >= 2
    for line in lines:
        assert font_measure(line) <= 900.5, (line, font_measure(line))


def test_空文本返回一行():
    assert wrap_text("   ", lambda t: len(t), 100) == [""]
