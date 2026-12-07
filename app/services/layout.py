"""正文排版决策：自动选 1–3 行与配套字号。

规则（与 README 一致）：
1. 先用模板的最小正文号试排，得到该文本最少需要几行；超过 3 行直接
   判 TEXT_TOO_LONG（这正是需求里的「排不下 3 行」）。
2. 再按 1/2/3 行的设计字号逐一试排，命中「行数 == 设计行数且每行不超宽」
   就采用该字号与行数（模板参数里 body_font_sizes 就是 1/2/3 行的设计字号）。
3. 若都不精确命中，退回到「按最少行数对应的设计字号」再排一次；仍不合法
   就用最小字号，接受实际行数。
4. 最后兜底：仍超过 3 行 → 422 TEXT_TOO_LONG。
"""
from __future__ import annotations

from dataclasses import dataclass

from ..errors import TextTooLongError
from .textwrap_cjk import lines_fit, wrap_text


@dataclass(frozen=True)
class Layout:
    lines: tuple[str, ...]
    font_size: int
    line_count: int
    content_width: float


def plan_layout(text: str, template, measure_for) -> Layout:
    """排版决策。measure_for(size) 返回「文本 -> 像素宽」函数。"""
    params = template.params
    width = float(params["content_width"])
    max_lines = int(params.get("max_lines", 3))
    designed = params["body_font_sizes"]
    min_size = int(params["min_body_font_size"])

    def attempt(size: int):
        measure = measure_for(size)
        lines = wrap_text(text, measure, width)
        return lines, lines_fit(lines, measure, width)

    min_lines, min_fits = attempt(min_size)
    if len(min_lines) > max_lines:
        raise TextTooLongError(
            f"正文在 {max_lines} 行内排不下（最小字号 {min_size}px 需要 {len(min_lines)} 行）",
            detail={
                "max_lines": max_lines,
                "min_font_size": min_size,
                "required_lines": len(min_lines),
                "text_length": len(text),
            },
        )

    for target in range(1, max_lines + 1):
        size = int(designed.get(str(target), min_size))
        lines, fits = attempt(size)
        if len(lines) == target and fits:
            return Layout(tuple(lines), size, target, width)

    fallback_size = int(designed.get(str(len(min_lines)), min_size))
    lines, fits = attempt(fallback_size)
    if len(lines) <= max_lines and fits:
        return Layout(tuple(lines), fallback_size, len(lines), width)

    if min_fits and len(min_lines) <= max_lines:
        return Layout(tuple(min_lines), min_size, len(min_lines), width)

    raise TextTooLongError(
        f"正文在 {max_lines} 行内排不下",
        detail={"max_lines": max_lines, "required_lines": len(min_lines), "text_length": len(text)},
    )
