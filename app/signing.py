from __future__ import annotations

import hashlib
import hmac
import time


def build_timestamp() -> str:
    return str(int(time.time() * 1000))


def should_include_body_in_sign(method: str) -> bool:
    return method.upper() == "POST"


def build_signature(secret_key: str, timestamp: str, method: str, path: str, body: bytes) -> str:
    normalized_method = method.upper()
    text = f"{timestamp}{normalized_method}{path}"

    if should_include_body_in_sign(normalized_method) and body:
        text += body.decode("utf-8")

    return hmac.new(
        secret_key.encode("utf-8"),
        text.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
