"""接口层：渲染、422、草稿水印、签名链接、写 content。

需要 PostgreSQL 16（DATABASE_URL 环境变量）。没配库时整组跳过。
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

DATABASE_URL = os.environ.get("DATABASE_URL", "")

pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="未配置 DATABASE_URL，跳过数据库相关用例")


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    from app.config import load_settings
    from app.main import create_app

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
def seeded():
    """返回 (output_id, {key: version_id})。"""
    from sqlalchemy import select

    from app import db
    from app.models import IpOutput, IpOutputVersion
    from app.seed_data import SEED_QUOTES

    db.init_engine(os.environ["DATABASE_URL"])
    session = db.SessionLocal()
    try:
        mapping = {}
        outputs = {}
        for seed in SEED_QUOTES:
            output = session.execute(
                select(IpOutput).where(IpOutput.program_ref == seed.program_ref)
            ).scalars().first()
            if output is None:
                pytest.skip("数据库里没有种子数据，请先运行 scripts/seed_db.py")
            outputs[seed.key] = output
            version = session.execute(
                select(IpOutputVersion).where(
                    IpOutputVersion.output_id == output.id,
                    IpOutputVersion.quote_text == seed.text,
                )
            ).scalars().first()
            if version is None:
                pytest.skip("数据库里没有种子金句，请先运行 scripts/seed_db.py")
            mapping[seed.key] = version
        return outputs, mapping
    finally:
        session.close()


def test_模板清单接口(client):
    resp = client.get("/api/ip/quote-cards/templates")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 4
    sizes = {i["template_id"]: (i["width"], i["height"]) for i in items}
    assert sizes["vertical_light"] == (1080, 1440)
    assert sizes["square_dark"] == (1080, 1080)


def test_已审核金句渲染正式版(client, seeded):
    outputs, versions = seeded
    output = outputs["line-2"]
    version = versions["line-2"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "vertical_light",
            "speaker_name": "沈未央",
            "speaker_title": "产业研究主管（虚构）",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "final"
    assert body["review_status"] == "approved"
    assert body["width"] == 1080 and body["height"] == 1440
    assert body["line_count"] == 2
    assert body["image_key"].endswith(".png")
    assert "signature=" in body["image_url"]
    assert "expires_at=" in body["image_url"]


def test_未审核金句渲染草稿版(client, seeded):
    outputs, versions = seeded
    output = outputs["draft-pending"]
    version = versions["draft-pending"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "square_dark",
            "speaker_name": "方寸",
            "speaker_title": "产品负责人（虚构）",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "draft"
    assert body["review_status"] != "approved"


def test_长句返回422_TEXT_TOO_LONG(client, seeded):
    outputs, versions = seeded
    output = outputs["too-long"]
    version = versions["too-long"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "vertical_light",
            "speaker_name": "温叙",
            "speaker_title": "交付负责人（虚构）",
        },
    )
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["code"] == "TEXT_TOO_LONG"
    assert body["detail"]["max_lines"] == 3


def test_未知模板返回422(client, seeded):
    outputs, versions = seeded
    output = outputs["line-1"]
    version = versions["line-1"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "nope",
            "speaker_name": "林一舟",
            "speaker_title": "运营合伙人（虚构）",
        },
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "TEMPLATE_NOT_FOUND"


def test_签名链接可以取到图(client, seeded):
    outputs, versions = seeded
    output = outputs["line-1"]
    version = versions["line-1"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "square_light",
            "speaker_name": "林一舟",
            "speaker_title": "运营合伙人（虚构）",
        },
    )
    assert resp.status_code == 200, resp.text
    url = resp.json()["image_url"]
    path = url.split("https://cards.example.invalid", 1)[1]
    img_resp = client.get(path)
    assert img_resp.status_code == 200, img_resp.text
    assert img_resp.headers["content-type"] == "image/png"
    assert img_resp.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_签名被篡改返回403(client, seeded):
    outputs, versions = seeded
    output = outputs["line-1"]
    version = versions["line-1"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "square_light",
            "speaker_name": "林一舟",
            "speaker_title": "运营合伙人（虚构）",
        },
    )
    url = resp.json()["image_url"]
    path = url.split("https://cards.example.invalid", 1)[1].replace("signature=", "signature=x")
    bad = client.get(path)
    assert bad.status_code == 403
    assert bad.json()["code"] == "SIGNATURE_INVALID"


def test_渲染结果写入版本content(client, seeded):
    from sqlalchemy import select

    from app import db
    from app.models import IpOutputVersion

    outputs, versions = seeded
    output = outputs["line-3"]
    version = versions["line-3"]
    resp = client.post(
        f"/api/ip/outputs/{output.id}/quote-cards/render",
        json={
            "version_id": str(version.id),
            "template_id": "vertical_dark",
            "speaker_name": "顾北桥",
            "speaker_title": "招商负责人（虚构）",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    db.init_engine(os.environ["DATABASE_URL"])
    session = db.SessionLocal()
    try:
        row = session.execute(
            select(IpOutputVersion).where(IpOutputVersion.id == version.id)
        ).scalars().first()
        assert row is not None
        assert row.content["image_key"] == body["image_key"]
        assert row.content["template_id"] == "vertical_dark"
    finally:
        session.close()
