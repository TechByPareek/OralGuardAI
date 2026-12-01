"""Password hashing and short-lived JWT helpers for account routes."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, VerifyMismatchError
from fastapi import HTTPException

from api.config import jwt_expire_minutes, require_setting


_password_hasher = PasswordHasher()


# Convert a submitted password into an irreversible Argon2 hash for storage.
def hash_password(password: str) -> str:
    """Store only an Argon2 password hash, never the submitted password."""
    return _password_hasher.hash(password)


# Compare a submitted password to its hash without logging either value.
def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against its Argon2 hash without exposing either value."""
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, Argon2Error):
        return False


# Sign a token that identifies the user and includes its expiration time.
def create_access_token(user_id: str) -> str:
    """Create an HS256 token whose subject is the user's string id."""
    secret = require_setting("JWT_SECRET")
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=jwt_expire_minutes()
    )
    return jwt.encode(
        {"sub": user_id, "exp": expires_at},
        secret,
        algorithm="HS256",
    )


# Check a token's signature and expiration before trusting its user id.
def decode_token(token: str) -> dict[str, Any]:
    """Verify a signed token and reject missing, expired, or malformed claims."""
    secret = require_setting("JWT_SECRET")
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token.") from exc

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")
    return claims
