"""HS256 JWT access & refresh token utilities with env defaults."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


_LOCAL_SECRET = secrets.token_bytes(32)


def _secret() -> bytes:
    value = os.getenv("JWT_SECRET_KEY", "")
    if len(value) >= 32 and not value.startswith("dev-scopesignal"):
        return value.encode()
    if (
        os.getenv("SCOPESIGNAL_STORAGE") == "postgres"
        and os.getenv("SCOPESIGNAL_ENV") != "local"
    ):
        raise RuntimeError("Set a private JWT_SECRET_KEY of at least 32 characters")
    return _LOCAL_SECRET


def _access_ttl_seconds() -> int:
    return int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")) * 60


def _refresh_ttl_seconds() -> int:
    return int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")) * 86400


def _encode(payload: dict[str, Any]) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(_secret(), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def create_access_token(user_id: str, tenant_id: str, version: int = 0) -> str:
    now = int(time.time())
    return _encode(
        {
            "sub": user_id,
            "version": version,
            "tenant_id": tenant_id,
            "type": "access",
            "jti": secrets.token_hex(12),
            "iat": now,
            "exp": now + _access_ttl_seconds(),
        }
    )


def create_refresh_token(user_id: str, tenant_id: str, version: int = 0) -> str:
    now = int(time.time())
    return _encode(
        {
            "sub": user_id,
            "version": version,
            "tenant_id": tenant_id,
            "type": "refresh",
            "jti": secrets.token_hex(12),
            "iat": now,
            "exp": now + _refresh_ttl_seconds(),
        }
    )


def _decode_jwt(token: str, expected_type: str) -> dict[str, Any]:
    try:
        h_b64, p_b64, s_b64 = token.split(".")
    except ValueError as exc:
        raise PermissionError("Malformed JWT") from exc

    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    expected_sig = hmac.new(_secret(), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(s_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise PermissionError("Invalid JWT signature")

    payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    if payload.get("type") != expected_type:
        raise PermissionError("Invalid token type")
    if int(payload.get("exp", 0)) < int(time.time()):
        raise PermissionError("Token expired")
    return payload


def decode_jwt(token: str, expected_type: str) -> dict[str, Any]:
    try:
        claims = _decode_jwt(token, expected_type)
        if not all(
            isinstance(claims.get(k), str) and claims[k]
            for k in ("sub", "jti", "tenant_id")
        ):
            raise ValueError("Missing claims")
        return claims
    except (ValueError, TypeError, AttributeError, UnicodeError) as exc:
        raise PermissionError("Invalid session token") from exc
