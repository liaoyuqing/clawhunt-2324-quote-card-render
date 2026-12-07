"""二维码本地生成。

二维码内容指向节目页地址，前缀来自环境变量 SHOW_PAGE_BASE_URL；
生成过程完全离线，不调用任何在线二维码服务。
"""
from __future__ import annotations

import io

import qrcode
from PIL import Image


def build_show_page_url(base_url: str, program_ref: str, output_id: str) -> str:
    """拼节目页地址。"""
    base = base_url.rstrip("/")
    return f"{base}/shows/{program_ref}/outputs/{output_id}"


def make_qr_image(url: str, box_size: int = 10, border: int = 2) -> Image.Image:
    """生成二维码位图（RGBA）。"""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGBA")


def qr_png_bytes(url: str, box_size: int = 10, border: int = 2) -> bytes:
    """二维码 PNG 字节。"""
    img = make_qr_image(url, box_size=box_size, border=border)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def decode_qr_text(img: Image.Image) -> str:
    """从位图里读回二维码文本（自检用，避免引入额外识别依赖时降级为 None）。"""
    try:
        import pyzbar.pyzbar  # type: ignore
        from PIL import ImageOps

        data = pyzbar.decode(ImageOps.grayscale(img.convert("L")))
        return data[0].data.decode("utf-8") if data else ""
    except Exception:
        return ""
