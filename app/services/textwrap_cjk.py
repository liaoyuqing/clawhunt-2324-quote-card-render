"""中文排版折行（避头尾）。

核心做法：把「闭合标点」与它前面的字粘成一个不可拆的排版单元，
把「开启标点」与它后面的字粘成一个单元。于是折行算法在物理上
不可能在标点前换行 —— 这就是需求里的「不在标点前换行」。

另外：
1. 中日韩字符逐字可断行；拉丁字母与数字按整词断行；
2. 折行优先填满，不做两端对齐拉伸；
3. 空白在行首行尾丢弃。
"""
from __future__ import annotations

import re
from typing import Sequence

# 行首禁则：闭合标点不能起行（即「不在标点前换行」要防的那一类）
NO_LINE_START = frozenset("。，、；：！？）〕］｝〉》」』】〙〗”’·…—～%‰℃〞")
# 行尾禁则：开启标点不能收尾
NO_LINE_END = frozenset("（〔［｛〈《「『【〘〖“‘")

CJK_RANGES = (
    (0x3000, 0x303F),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0xFF00, 0xFFEF),
)

_RE_SPACE_BEFORE_CLOSE = re.compile(r"\s+(?=[%s])" % re.escape("".join(sorted(NO_LINE_START))))
_RE_SPACE_AFTER_OPEN = re.compile(r"(?<=[%s])\s+" % re.escape("".join(sorted(NO_LINE_END))))


def is_cjk(ch: str) -> bool:
    """是否按「每个字符可断行」处理。"""
    code = ord(ch)
    for low, high in CJK_RANGES:
        if low <= code <= high:
            return True
    return False


def is_word_char(ch: str) -> bool:
    """拉丁字母、数字与常见连接符，整词不断行。"""
    return (ch.isalnum() and not is_cjk(ch)) or ch in "_-@/+#&"


def normalize_text(text: str) -> str:
    """折叠空白，并去掉标点两侧的多余空格。"""
    normalized = re.sub(r"\s+", " ", text.replace("\r\n", "\n").replace("\n", " ")).strip()
    normalized = _RE_SPACE_BEFORE_CLOSE.sub("", normalized)
    normalized = _RE_SPACE_AFTER_OPEN.sub("", normalized)
    return normalized


def _raw_units(text: str) -> list[str]:
    """切成排版单元（尚未粘合）：CJK 逐字，拉丁整词，空白独立成单元。"""
    units: list[str] = []
    buf = ""
    for ch in text:
        if ch.isspace():
            if buf:
                units.append(buf)
                buf = ""
            units.append(" ")
        elif is_word_char(ch):
            buf += ch
        else:
            if buf:
                units.append(buf)
                buf = ""
            units.append(ch)
    if buf:
        units.append(buf)
    return units


def build_units(text: str) -> list[str]:
    """切分并粘合禁则标点，返回不可再拆的排版单元。"""
    units = _raw_units(text)
    merged: list[str] = []
    for unit in units:
        if not merged:
            merged.append(unit)
            continue
        prev = merged[-1]
        # 闭合标点粘到前一个非空白单元后面：保证不会在它之前换行
        if len(unit) == 1 and unit in NO_LINE_START:
            target = len(merged) - 1
            while target >= 0 and merged[target].strip() == "":
                target -= 1
            if target >= 0:
                merged[target] = merged[target] + unit
                del merged[target + 1 :]
                continue
        # 开启标点粘到后一个单元前面：保证不会在它之后换行
        if prev and prev[-1] in NO_LINE_END:
            merged[-1] = prev + unit
            continue
        merged.append(unit)
    return merged


def wrap_text(text: str, measure, max_width: float) -> list[str]:
    """按最大宽度折行。

    参数 measure：文本 -> 像素宽度的函数。
    返回折好的行列表（行首行尾无空白）。
    """
    normalized = normalize_text(text)
    if not normalized:
        return [""]
    units = build_units(normalized)
    lines: list[str] = []
    current = ""
    width = 0.0
    for unit in units:
        unit_width = measure(unit)
        if current and width + unit_width > max_width:
            lines.append(current)
            current = unit
            width = unit_width
        else:
            current += unit
            width += unit_width
    if current:
        lines.append(current)
    return [line.strip() for line in lines if line.strip()] or [""]


def lines_fit(lines: Sequence[str], measure, max_width: float) -> bool:
    """每行是否都不超宽。"""
    return all(measure(line) <= max_width + 0.5 for line in lines)


def violates_kinsoku(lines: Sequence[str]) -> list[str]:
    """返回违反禁则的行（行首闭合标点 / 行尾开启标点）。正常应为空。"""
    bad: list[str] = []
    for line in lines:
        if not line:
            continue
        if line[0] in NO_LINE_START:
            bad.append(line)
        if line[-1] in NO_LINE_END:
            bad.append(line)
    return bad


def starts_with_forbidden(lines: Sequence[str]) -> list[str]:
    """返回以闭合标点开头的行。正常应为空（= 没在标点前换行）。"""
    return [line for line in lines if line and line[0] in NO_LINE_START]
