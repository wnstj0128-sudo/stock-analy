from __future__ import annotations

import pytest

from app.security import SAFE_MISSING_ENV_MESSAGE, assert_credentials_or_raise, redact_sensitive


def test_missing_credentials_use_safe_message() -> None:
    with pytest.raises(RuntimeError) as exc_info:
        assert_credentials_or_raise(None, None)
    assert str(exc_info.value) == SAFE_MISSING_ENV_MESSAGE


def test_redact_sensitive_nested_values() -> None:
    payload = {
        "Authorization": "Bearer secret",
        "nested": {
            "client_secret": "hidden",
            "visible": "ok",
        },
    }
    redacted = redact_sensitive(payload)
    assert redacted["Authorization"] == "[REDACTED]"
    assert redacted["nested"]["client_secret"] == "[REDACTED]"
    assert redacted["nested"]["visible"] == "ok"
