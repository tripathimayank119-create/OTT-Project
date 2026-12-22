"""JWT and password hashing utilities."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from argon2 import PasswordHasher

from app.core.config import settings

ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"

USER_ROLE = "user"
ADMIN_ROLE = "admin"

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a password with Argon2."""
    return _password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against a stored Argon2 hash."""
    try:
        return _password_hasher.verify(hashed_password, password)
    except Exception:
        return False


def _token_expiry(token_type: str) -> datetime:
    if token_type == ACCESS_TOKEN_TYPE:
        return datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


def _encode_token(subject: str, token_type: str, extra: Optional[dict] = None) -> str:
    now = datetime.now(timezone.utc)
    payload: dict = {
        "sub": str(subject),
        "type": token_type,
        # unique id so tokens minted in the same second never collide
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": _token_expiry(token_type),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    if expires_delta is not None:
        return jwt.encode(
            {
                "sub": str(subject),
                "type": ACCESS_TOKEN_TYPE,
                "jti": str(uuid.uuid4()),
                "iat": datetime.now(timezone.utc),
                "exp": datetime.now(timezone.utc) + expires_delta,
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
    return _encode_token(subject, ACCESS_TOKEN_TYPE)


def create_refresh_token(subject: str, extra: Optional[dict] = None) -> str:
    """Create a JWT refresh token."""
    return _encode_token(subject, REFRESH_TOKEN_TYPE, extra)


def decode_token(token: str, expected_type: Optional[str] = None) -> dict:
    """Decode and validate a JWT, optionally checking its type."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.PyJWTError as exc:
        raise exc
    if expected_type is not None and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Invalid token type: expected {expected_type}")
    return payload


def decode_access_token(token: str) -> dict:
    """Decode and validate an access token."""
    return decode_token(token, expected_type=ACCESS_TOKEN_TYPE)


def decode_refresh_token(token: str) -> dict:
    """Decode and validate a refresh token."""
    return decode_token(token, expected_type=REFRESH_TOKEN_TYPE)
