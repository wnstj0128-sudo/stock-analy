from __future__ import annotations

from collections.abc import Mapping
from typing import Any


SAFE_MISSING_ENV_MESSAGE = "환경변수가 설정되지 않았습니다"

SENSITIVE_KEYS = {
    "authorization",
    "client_secret",
    "access_token",
    "refresh_token",
    "tossinvest_client_id",
    "tossinvest_client_secret",
    "tossinvest_account",
    "TOSSINVEST_CLIENT_ID",
    "TOSSINVEST_CLIENT_SECRET",
    "TOSSINVEST_ACCOUNT",
}


def is_sensitive_key(key: str) -> bool:
    normalized = key.lower()
    return normalized in {item.lower() for item in SENSITIVE_KEYS}


def redact_sensitive(payload: Any) -> Any:
    if isinstance(payload, Mapping):
        redacted: dict[str, Any] = {}
        for key, value in payload.items():
            redacted[str(key)] = "[REDACTED]" if is_sensitive_key(str(key)) else redact_sensitive(value)
        return redacted
    if isinstance(payload, list):
        return [redact_sensitive(item) for item in payload]
    if isinstance(payload, tuple):
        return tuple(redact_sensitive(item) for item in payload)
    return payload


def safe_log_context(**kwargs: Any) -> dict[str, Any]:
    return redact_sensitive(kwargs)


def assert_credentials_or_raise(client_id: str | None, client_secret: str | None) -> None:
    if not client_id or not client_secret:
        raise RuntimeError(SAFE_MISSING_ENV_MESSAGE)
