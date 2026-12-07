"""取图路由的对象键安全：路径穿越 / 绝对路径 / URL 编码穿越 都要被挡。

每个用例都先用**有效签名**对同一个 key 签名再发请求，
这样「被拒」只可能是存储层/路由层拒绝，而不是签名校验拒绝。
"""
from __future__ import annotations

import urllib.parse

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app
from app.services.storage import LocalFileObjectStorage


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    settings = load_settings()
    storage_root = tmp_path_factory.mktemp("objects")
    settings = settings.__class__(
        **{
            **settings.__dict__,
            "object_storage_root": str(storage_root),
            "public_base_url": "https://cards.example.invalid",
        }
    )
    app = create_app(settings)
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def container(client):
    return client.app.state.container


def _signed_query(container, key: str) -> str:
    """用有效签名给 key 签名，返回 query 串。"""
    expires_at, signature = container.signer.sign(key)
    return urllib.parse.urlencode({"expires_at": str(expires_at), "signature": signature})


def test_相对路径穿越键被存储层拒绝(client, container):
    """key 含 ../ ：签名有效，但存储层必须拒绝（不是签名拒绝）。"""
    key = "quote-cards/../../.env"
    query = _signed_query(container, key)
    url = "/api/ip/quote-cards/objects/" + urllib.parse.quote(key, safe="") + "?" + query
    resp = client.get(url)
    assert resp.status_code == 400, resp.text
    body = resp.json()
    assert body["code"] == "INVALID_OBJECT_KEY", body
    assert "路径穿越" in body["message"], body


def test_绝对路径键被拒绝(client, container):
    """key 是绝对路径或带盘符：必须被拒绝，不能逃出存储根目录。"""
    win_drive = "C:" + "/Windows/win.ini"   # 拼出来，避免在源码里留盘符绝对路径字面量
    for key in ["/etc/passwd", "C:/Windows/win.ini", win_drive]:
        query = _signed_query(container, key)
        url = "/api/ip/quote-cards/objects/" + urllib.parse.quote(key, safe="") + "?" + query
        resp = client.get(url)
        assert resp.status_code == 400, (key, resp.status_code, resp.text)
        body = resp.json()
        assert body["code"] == "INVALID_OBJECT_KEY", (key, body)


def test_存储层直接调用也拒绝穿越键(tmp_path):
    """不经过 HTTP，直接调存储层：穿越键与绝对路径键都必须抛错。"""
    from app.errors import InvalidObjectKeyError

    storage = LocalFileObjectStorage(tmp_path)
    for key in [
        "quote-cards/../../.env",
        "../../etc/passwd",
        "..\\..\\windows\\win.ini",
        "/etc/passwd",
        "C:/Windows/win.ini",
        "",
    ]:
        with pytest.raises(InvalidObjectKeyError):
            storage._path(key)


def test_存储层解析后的路径一定在根目录内(tmp_path):
    """正常键解析后必须落在根目录内。"""
    storage = LocalFileObjectStorage(tmp_path)
    root = tmp_path.resolve()
    target = storage._path("quote-cards/org/20261207/abc.png")
    resolved = target.resolve()
    assert resolved == root or root in resolved.parents


def test_URL编码穿越到路由后仍被拒绝(client, container):
    """%2e%2e%2f 经 URL 到达路由后解码成 ../ ，仍必须被拒绝。"""
    key = "quote-cards/../../.env"
    query = _signed_query(container, key)
    encoded = "quote-cards/%2e%2e%2f%2e%2e%2f.env"
    url = "/api/ip/quote-cards/objects/" + encoded + "?" + query
    resp = client.get(url)
    assert resp.status_code == 400, resp.text
    body = resp.json()
    assert body["code"] == "INVALID_OBJECT_KEY", body


def test_URL编码的绝对路径也被拒绝(client, container):
    """%2fetc%2fpasswd 编码后的绝对路径同样被拒。"""
    key = "/etc/passwd"
    query = _signed_query(container, key)
    encoded = "%2fetc%2fpasswd"
    url = "/api/ip/quote-cards/objects/" + encoded + "?" + query
    resp = client.get(url)
    assert resp.status_code == 400, resp.text
    assert resp.json()["code"] == "INVALID_OBJECT_KEY", resp.text


def test_正常键取图成功(client, container):
    """正常 key：先放进存储，再带有效签名取回 PNG 字节。"""
    key = "quote-cards/safety-check/normal.png"
    png = b"\x89PNG\r\n\x1a\n" + b"fake-png-bytes-for-safety-test"
    container.storage.put(key, png, "image/png")
    query = _signed_query(container, key)
    url = "/api/ip/quote-cards/objects/" + urllib.parse.quote(key, safe="/") + "?" + query
    resp = client.get(url)
    assert resp.status_code == 200, resp.text
    assert resp.content == png
    assert resp.headers["content-type"] == "image/png"


def test_签名错误仍然是403而不是400(client, container):
    """反向对照：签名不合法仍然走 SIGNATURE_INVALID（403）。"""
    key = "quote-cards/safety-check/normal.png"
    url = "/api/ip/quote-cards/objects/" + urllib.parse.quote(key, safe="/") + "?expires_at=1&signature=bogus"
    resp = client.get(url)
    assert resp.status_code == 403, resp.text
    assert resp.json()["code"] == "SIGNATURE_INVALID", resp.text
