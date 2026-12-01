"""Small helpers for reading local and deployment configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


# Read a required setting without revealing its value in errors or logs.
def require_setting(name: str) -> str:
    """Return a required setting or a safe 503 message when it is absent."""
    value = os.getenv(name)
    if not value:
        raise HTTPException(
            status_code=503,
            detail=f"Account services are not configured: set {name}.",
        )
    return value


# Use a one-hour token lifetime unless the developer chooses another value.
def jwt_expire_minutes() -> int:
    """Read the token lifetime, using one hour when no override is provided."""
    raw_value = os.getenv("JWT_EXPIRE_MINUTES") or "60"
    try:
        minutes = int(raw_value)
    except ValueError as exc:
        raise HTTPException(
            status_code=503,
            detail="Account services are not configured: JWT_EXPIRE_MINUTES must be an integer.",
        ) from exc
    if minutes < 1:
        raise HTTPException(
            status_code=503,
            detail="Account services are not configured: JWT_EXPIRE_MINUTES must be positive.",
        )
    return minutes
