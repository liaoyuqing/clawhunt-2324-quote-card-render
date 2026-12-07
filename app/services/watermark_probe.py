"""草稿水印的机器可读探测。

做法：把「同一模板 + 同一文案」的正式版与草稿版逐像素比较，
差异区域就是水印覆盖到的区域。

判定（全部满足才算带水印）：
1. 差异像素数 > 阈值（说明图上确实多了一层内容）；
2. 差异像素分布在多个分离的连通块上（说明是斜铺的多个水印，
   而不是整体调色或压缩差异）；
3. 差异区域里存在横跨整块的灰阶像素（草稿水印是灰的）。
"""
from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageChops


@dataclass(frozen=True)
class WatermarkProbe:
    has_watermark: bool
    diff_pixels: int
    diff_ratio: float
    blob_count: int
    gray_diff_pixels: int
    note: str


def _count_blobs(mask: Image.Image, min_size: int = 40) -> int:
    """数一数二值掩膜里的连通块数量（4 邻域，迭代式泛洪）。"""
    width, height = mask.size
    pixels = mask.load()
    seen = [[False] * height for _ in range(width)]
    blobs = 0
    for sx in range(width):
        for sy in range(height):
            if seen[sx][sy] or pixels[sx, sy] == 0:
                continue
            blobs += 1
            stack = [(sx, sy)]
            seen[sx][sy] = True
            size = 0
            while stack:
                x, y = stack.pop()
                size += 1
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < width and 0 <= ny < height and not seen[nx][ny] and pixels[nx, ny] != 0:
                        seen[nx][ny] = True
                        stack.append((nx, ny))
            if size < min_size:
                blobs -= 1
    return blobs


def probe_watermark(final_png: bytes, draft_png: bytes) -> WatermarkProbe:
    """比较正式版与草稿版，判断草稿版是否多出斜铺水印。"""
    import io

    final = Image.open(io.BytesIO(final_png)).convert("RGB")
    draft = Image.open(io.BytesIO(draft_png)).convert("RGB")
    if final.size != draft.size:
        return WatermarkProbe(False, 0, 0.0, 0, 0, "两张图尺寸不同，无法比较")

    diff = ImageChops.difference(final, draft)
    gray = diff.convert("L")
    mask = gray.point(lambda v: 255 if v > 8 else 0)
    diff_pixels = sum(mask.histogram()[255:])
    total = final.size[0] * final.size[1]
    ratio = diff_pixels / total if total else 0.0

    # 差异像素里「灰」的个数：草稿水印用灰色，RGB 三通道接近。
    diff_rgb = diff.load()
    gray_diff = 0
    for y in range(final.size[1]):
        for x in range(final.size[0]):
            r, g, b = diff_rgb[x, y][:3]
            if r + g + b > 12 and abs(r - g) <= 6 and abs(g - b) <= 6 and abs(r - b) <= 6:
                gray_diff += 1

    blobs = _count_blobs(mask)
    has = diff_pixels > 500 and blobs >= 3 and gray_diff > 200
    note = "差异像素=%d 占比=%.4f 连通块=%d 灰阶差异=%d" % (diff_pixels, ratio, blobs, gray_diff)
    return WatermarkProbe(has, diff_pixels, ratio, blobs, gray_diff, note)
