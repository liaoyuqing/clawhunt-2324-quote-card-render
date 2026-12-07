"""AC2：未审核金句渲染出的图片带「草稿」水印。"""
from __future__ import annotations

import pytest

from app.services.templates import TEMPLATE_IDS
from app.services.watermark_probe import probe_watermark


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_草稿版与正式版存在可测差异(renderer, registry, template_id):
    template = registry.get(template_id)
    kwargs = dict(
        template=template,
        quote_text="先跑通，再放大。",
        speaker_name="方寸",
        speaker_title="产品负责人（虚构）",
        program_ref="show-beta",
        output_id="test-output",
    )
    final = renderer.render(mode="final", **kwargs)
    draft = renderer.render(mode="draft", **kwargs)
    probe = probe_watermark(final.png_bytes, draft.png_bytes)
    assert probe.has_watermark, probe.note
    assert probe.blob_count >= 3, probe.note
    assert probe.gray_diff_pixels > 200, probe.note


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_两次正式版渲染完全一致(renderer, registry, template_id):
    """反向对照：没有水印时不该有差异。"""
    template = registry.get(template_id)
    kwargs = dict(
        template=template,
        quote_text="先跑通，再放大。",
        speaker_name="方寸",
        speaker_title="产品负责人（虚构）",
        program_ref="show-beta",
        output_id="test-output",
    )
    a = renderer.render(mode="final", **kwargs)
    b = renderer.render(mode="final", **kwargs)
    probe = probe_watermark(a.png_bytes, b.png_bytes)
    assert not probe.has_watermark, probe.note


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_水印是斜铺的多个连通块(renderer, registry, template_id):
    template = registry.get(template_id)
    kwargs = dict(
        template=template,
        quote_text="先跑通，再放大。",
        speaker_name="方寸",
        speaker_title="产品负责人（虚构）",
        program_ref="show-beta",
        output_id="test-output",
    )
    final = renderer.render(mode="final", **kwargs)
    draft = renderer.render(mode="draft", **kwargs)
    probe = probe_watermark(final.png_bytes, draft.png_bytes)
    assert probe.diff_ratio > 0.01, probe.note
    assert probe.blob_count >= 4, probe.note
