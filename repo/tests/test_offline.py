"""AC4：断网环境下渲染成功，无对外网络请求。"""
from __future__ import annotations

import socket

import pytest

from app.services.templates import TEMPLATE_IDS


class NetworkBlocked(AssertionError):
    pass


@pytest.fixture()
def no_network(monkeypatch):
    """把 socket 的连接入口全部封死；任何对外请求都会立刻报错。"""
    real_socket = socket.socket

    def blocked(*args, **kwargs):
        raise NetworkBlocked("渲染期间不允许发起任何网络连接")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    return blocked


@pytest.mark.parametrize("template_id", TEMPLATE_IDS)
def test_断网下渲染成功(no_network, renderer, registry, template_id):
    template = registry.get(template_id)
    result = renderer.render(
        template=template,
        quote_text="把简单留给客户，把复杂留给自己。",
        speaker_name="沈未央",
        speaker_title="产业研究主管（虚构）",
        program_ref="show-alpha",
        output_id="test-output",
        mode="draft",
    )
    assert result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert result.width == template.width
    assert result.height == template.height


def test_断网下二维码仍然本地生成(no_network, settings):
    from app.services.qrcode_local import build_show_page_url, make_qr_image

    url = build_show_page_url(settings.show_page_base_url, "show-alpha", "test-output")
    img = make_qr_image(url)
    assert img.size[0] > 0 and img.size[1] > 0


def test_渲染期间没有任何对外请求_记录socket调用(renderer, registry, monkeypatch):
    """记录法：统计 socket.socket / create_connection 的调用次数，应为 0。"""
    calls = []
    real_socket = socket.socket
    real_connect = socket.create_connection

    def spy_socket(*args, **kwargs):
        calls.append("socket")
        return real_socket(*args, **kwargs)

    def spy_connect(*args, **kwargs):
        calls.append("create_connection")
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(socket, "socket", spy_socket)
    monkeypatch.setattr(socket, "create_connection", spy_connect)
    for template_id in TEMPLATE_IDS:
        template = registry.get(template_id)
        renderer.render(
            template=template,
            quote_text="把复杂留给自己。",
            speaker_name="林一舟",
            speaker_title="运营合伙人（虚构）",
            program_ref="show-alpha",
            output_id="test-output",
            mode="final",
        )
    assert calls == [], calls
