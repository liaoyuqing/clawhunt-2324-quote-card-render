"""业务异常。所有异常都带机器可读的 code。"""
from __future__ import annotations

from typing import Any


class QuoteCardError(Exception):
    """带 HTTP 状态码与错误码的业务异常。"""

    status_code: int = 400
    code: str = "BAD_REQUEST"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, detail: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.detail = detail or {}


class TextTooLongError(QuoteCardError):
    """正文在 3 行内排不下。"""

    status_code = 422
    code = "TEXT_TOO_LONG"


class TemplateNotFoundError(QuoteCardError):
    status_code = 422
    code = "TEMPLATE_NOT_FOUND"


class OutputNotFoundError(QuoteCardError):
    status_code = 404
    code = "OUTPUT_NOT_FOUND"


class VersionNotFoundError(QuoteCardError):
    status_code = 404
    code = "VERSION_NOT_FOUND"


class SignatureInvalidError(QuoteCardError):
    status_code = 403
    code = "SIGNATURE_INVALID"


class LinkExpiredError(QuoteCardError):
    status_code = 410
    code = "LINK_EXPIRED"


class ObjectNotFoundError(QuoteCardError):
    status_code = 404
    code = "OBJECT_NOT_FOUND"


class InvalidObjectKeyError(QuoteCardError):
    """对象键非法（路径穿越 / 绝对路径 / 空键）。

    这类错误来自客户端提交的键，不是服务端故障，所以映射成 400 而不是 500。
    """

    status_code = 400
    code = "INVALID_OBJECT_KEY"


class StorageError(QuoteCardError):
    status_code = 500
    code = "STORAGE_ERROR"


class ReviewQueueUnavailableError(QuoteCardError):
    status_code = 503
    code = "REVIEW_QUEUE_UNAVAILABLE"
