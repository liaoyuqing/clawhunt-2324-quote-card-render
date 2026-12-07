"""金句卡渲染器。

纯本地渲染：字体来自镜像内打包文件，二维码本地生成，
模板参数来自本地 JSON，全程不发起任何对外网络请求。

图层顺序：背景 → 草稿水印（仅草稿版）→ 正文与装饰。
水印画在内容之下，保证金句正文的笔画不被水印糊住，
同时水印在卡片大片留白区清晰可见。
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageDraw

from ..config import Settings
from .fonts import load_font
from .layout import Layout, plan_layout
from .qrcode_local import build_show_page_url, make_qr_image
from .templates import Template


@dataclass(frozen=True)
class RenderResult:
    png_bytes: bytes
    width: int
    height: int
    line_count: int
    font_size: int
    lines: tuple[str, ...]
    mode: str
    template_id: str
    show_page_url: str


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _measure_for(font_path: str):
    """返回一个工厂：字号 -> 文本宽度函数。"""

    def factory(size: int):
        font = load_font(font_path, size)

        def measure(text: str) -> float:
            return font.getlength(text)

        return measure

    return factory


class QuoteCardRenderer:
    """把一条金句渲染成 PNG。"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._regular = settings.font_regular_path
        self._bold = settings.font_bold_path

    def render(
        self,
        *,
        template: Template,
        quote_text: str,
        speaker_name: str,
        speaker_title: str,
        program_ref: str,
        output_id: str,
        mode: str,
        eyebrow: str = "会员空间 · 金句卡",
    ) -> RenderResult:
        params = template.params
        width = template.width
        height = template.height
        bg = _hex_to_rgb(params["background"])
        fg = _hex_to_rgb(params["foreground"])
        accent = _hex_to_rgb(params["accent"])
        muted = _hex_to_rgb(params["muted"])
        divider = _hex_to_rgb(params["divider"])

        image = Image.new("RGB", (width, height), bg)

        # 草稿水印画在内容之下：正文笔画不被糊住，水印在留白区清晰可见。
        if mode == "draft":
            layer = self._build_watermark_layer(width, height, params["watermark"])
            image.paste(Image.alpha_composite(image.convert("RGBA"), layer).convert("RGB"), (0, 0))

        draw = ImageDraw.Draw(image)

        bar = params["accent_bar"]
        draw.rectangle([bar["x"], bar["y"], bar["x"] + bar["w"], bar["y"] + bar["h"]], fill=accent)
        eyebrow_font = load_font(self._regular, int(params["eyebrow_size"]))
        draw.text((bar["x"] + bar["w"] + 20, bar["y"] - 10), eyebrow, font=eyebrow_font, fill=muted)

        layout: Layout = plan_layout(quote_text, template, _measure_for(self._regular))
        body_font = load_font(self._regular, layout.font_size)
        line_height = int(layout.font_size * float(params["line_spacing_ratio"]))
        body_box = params["body_box"]
        y = int(body_box["top"])
        for line in layout.lines:
            draw.text((int(params["margin_x"]), y), line, font=body_font, fill=fg)
            y += line_height

        qm = params.get("quote_mark") or {}
        if qm.get("enabled"):
            qfont = load_font(self._bold, int(qm["size"]))
            draw.text((int(qm["x"]), int(qm["y"])), "“", font=qfont, fill=accent)

        draw.line(
            [(int(params["margin_x"]), int(params["divider_y"])), (width - int(params["margin_x"]), int(params["divider_y"]))],
            fill=divider,
            width=2,
        )

        sp = params["speaker"]
        name_font = load_font(self._bold, int(sp["name_size"]))
        title_font = load_font(self._regular, int(sp["title_size"]))
        draw.text((int(params["margin_x"]), int(sp["name_y"])), speaker_name, font=name_font, fill=fg)
        draw.text((int(params["margin_x"]), int(sp["title_y"])), speaker_title, font=title_font, fill=muted)

        show_url = build_show_page_url(self.settings.show_page_base_url, program_ref, output_id)
        qr_spec = params["qr"]
        qr_img = make_qr_image(show_url)
        qr_img = qr_img.resize((int(qr_spec["size"]), int(qr_spec["size"])), Image.NEAREST)
        image.paste(qr_img.convert("RGB"), (int(qr_spec["x"]), int(qr_spec["y"])))
        caption_font = load_font(self._regular, int(qr_spec["caption_size"]))
        draw.text((int(qr_spec["x"]), int(qr_spec["caption_y"])), "扫码看完整节目", font=caption_font, fill=muted)

        buf = io.BytesIO()
        image.save(buf, format="PNG", optimize=True)
        return RenderResult(
            png_bytes=buf.getvalue(),
            width=width,
            height=height,
            line_count=layout.line_count,
            font_size=layout.font_size,
            lines=layout.lines,
            mode=mode,
            template_id=template.template_id,
            show_page_url=show_url,
        )

    def watermark_layer(self, spec: dict) -> Image.Image:
        """单独生成水印图层（自检与证据用）：返回 RGBA 图层。"""
        width = int(spec["_canvas_width"])
        height = int(spec["_canvas_height"])
        layer = self._build_watermark_layer(width, height, spec)
        return layer

    def _build_watermark_layer(self, width: int, height: int, spec: dict) -> Image.Image:
        """构造斜铺「草稿」水印图层。"""
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        font = load_font(self._bold, int(spec["font_size"]))
        draw = ImageDraw.Draw(layer)
        text = spec.get("text", "草稿")
        alpha = int(spec.get("opacity", 60))
        color = (120, 120, 120, alpha)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tile_w = int(spec.get("tile_w", 340))
        tile_h = int(spec.get("tile_h", 250))
        step_x = max(tile_w, tw + 40)
        step_y = max(tile_h, th + 40)
        for row, y in enumerate(range(-tile_h, height + tile_h, step_y)):
            offset = 0 if row % 2 == 0 else step_x // 2
            for x in range(-tile_w + offset, width + tile_w, step_x):
                draw.text((x, y), text, font=font, fill=color)
        return layer.rotate(float(spec.get("rotate", 30)), resample=Image.BICUBIC, expand=False)
