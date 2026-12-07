"""字体加载。字体文件随镜像打包，运行期不联网下载。"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont


class FontNotFoundError(RuntimeError):
    pass


@lru_cache(maxsize=64)
def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    """按路径与字号加载字体（带缓存）。"""
    if not os.path.isfile(path):
        raise FontNotFoundError(f"字体文件不存在：{path}")
    return ImageFont.truetype(path, size)


def font_files(regular_path: str, bold_path: str) -> list[Path]:
    """列出镜像内打包的字体文件，用于自检。"""
    return [Path(regular_path), Path(bold_path)]
