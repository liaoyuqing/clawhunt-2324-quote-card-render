"""对象存储抽象 + 签名链接。

默认后端是本地文件系统（本地对象存储），写 PNG 到 root 目录；
签名链接用 HMAC-SHA256，密钥来自环境变量，有效期默认 1 小时。
对接点：生产环境把 ObjectStorage 实现换成 S3/OSS/MinIO 即可，其余代码不动。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlencode

from ..errors import LinkExpiredError, ObjectNotFoundError, SignatureInvalidError, StorageError


@dataclass(frozen=True)
class StoredObject:
    key: str
    size: int
    content_type: str


class ObjectStorage:
    """对象存储接口。"""

    def put(self, key: str, data: bytes, content_type: str = "image/png") -> StoredObject:
        raise NotImplementedError

    def get(self, key: str) -> bytes:
        raise NotImplementedError

    def exists(self, key: str) -> bool:
        raise NotImplementedError


class LocalFileObjectStorage(ObjectStorage):
    """本地文件系统对象存储。key 形如 quote-cards/{org}/{yyyy}/{uuid}.png。"""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        safe = key.replace("\\", "/").lstrip("/")
        if ".." in safe.split("/"):
            raise StorageError("非法的对象键")
        return self.root / safe

    def put(self, key: str, data: bytes, content_type: str = "image/png") -> StoredObject:
        target = self._path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, target)
        return StoredObject(key=key, size=len(data), content_type=content_type)

    def get(self, key: str) -> bytes:
        target = self._path(key)
        if not target.is_file():
            raise ObjectNotFoundError(f"对象不存在：{key}")
        return target.read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()


class SignedUrlSigner:
    """HMAC-SHA256 签名链接。"""

    def __init__(self, secret: str, ttl_seconds: int = 3600):
        if not secret:
            raise StorageError("签名密钥为空")
        self._secret = secret.encode("utf-8")
        self.ttl_seconds = ttl_seconds

    def sign(self, key: str, expires_at: int | None = None) -> tuple[int, str]:
        if expires_at is None:
            expires_at = int(time.time()) + self.ttl_seconds
        payload = f"{key}:{expires_at}".encode("utf-8")
        digest = hmac.new(self._secret, payload, hashlib.sha256).digest()
        sig = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
        return expires_at, sig

    def verify(self, key: str, expires_at: int, signature: str) -> None:
        expected_exp, expected_sig = self.sign(key, expires_at)
        if not hmac.compare_digest(expected_sig, signature or ""):
            raise SignatureInvalidError("签名校验失败")
        if expires_at != expected_exp:
            raise SignatureInvalidError("签名校验失败")
        if int(time.time()) > expires_at:
            raise LinkExpiredError("签名链接已过期")


def build_signed_url(base_url: str, path_template: str, key: str, expires_at: int, signature: str) -> str:
    """拼出可访问的签名 URL。"""
    query = urlencode({"expires_at": str(expires_at), "signature": signature})
    quoted = quote(key, safe="/")
    base = base_url.rstrip("/")
    return f"{base}{path_template.format(key=quoted)}?{query}"
