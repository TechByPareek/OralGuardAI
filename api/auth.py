"""Authentication dependencies and endpoints for optional user accounts."""

from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.errors import DuplicateKeyError

from api.config import jwt_expire_minutes, require_setting
from api.database import get_db
from api.schemas import AuthResponse, LoginRequest, PublicUser, RegisterRequest
from api.security import create_access_token, decode_token, hash_password, verify_password


auth_router = APIRouter(prefix="/auth", tags=["authentication"])
_bearer = HTTPBearer(auto_error=False)
_attempts: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_attempts_lock = Lock()
_LIMIT_WINDOW_SECONDS = 15 * 60
_MAX_ATTEMPTS = 10


# Keep recent attempts in memory only; never save client IP addresses to MongoDB.
def _check_auth_rate_limit(request: Request, action: str) -> None:
    """Allow at most ten sign-in or registration attempts per IP per 15 minutes."""
    client_ip = request.client.host if request.client else "unknown"
    key = (action, client_ip)
    now = monotonic()
    with _attempts_lock:
        for old_key in list(_attempts):
            old_attempts = _attempts[old_key]
            while old_attempts and now - old_attempts[0] >= _LIMIT_WINDOW_SECONDS:
                old_attempts.popleft()
            if not old_attempts:
                del _attempts[old_key]
        attempts = _attempts[key]
        if len(attempts) >= _MAX_ATTEMPTS:
            raise HTTPException(
                status_code=429,
                detail="Too many attempts. Please wait 15 minutes and try again.",
            )
        attempts.append(now)


# Accept guest requests without a token and validate any token that is supplied.
def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict[str, Any] | None:
    """Return token identity when supplied, or None so guests can still predict."""
    if credentials is None:
        return None

    claims = decode_token(credentials.credentials)
    try:
        object_id = ObjectId(claims["sub"])
    except (KeyError, InvalidId) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token.") from exc
    return {"id": str(object_id), "_id": object_id}


# Require both a valid token and a matching account in the database.
def get_current_user(
    optional_user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """Require a valid token and an account that still exists in MongoDB."""
    if optional_user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")

    user = get_db()["users"].find_one({"_id": optional_user["_id"]})
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    user["id"] = str(user["_id"])
    return user


# Shape a user profile so that it never contains the password hash.
def _public_user(user_id: ObjectId, email: str, name: str | None) -> PublicUser:
    """Build the safe account shape returned to the browser."""
    return PublicUser(id=str(user_id), email=email, name=name)


# Make a login response from a stored user record.
def _auth_response(user: dict[str, Any]) -> AuthResponse:
    """Create a token and a public profile without exposing stored password hashes."""
    user_id = user["_id"]
    return AuthResponse(
        access_token=create_access_token(str(user_id)),
        token_type="bearer",
        user=_public_user(user_id, user["email"], user.get("name")),
    )


# Normalize the email, hash the password, and create the new account.
@auth_router.post("/register", response_model=AuthResponse, status_code=201)
def register(
    payload: RegisterRequest,
    request: Request,
) -> AuthResponse:
    """Create an account after normalizing its email and hashing its password."""
    _check_auth_rate_limit(request, "register")
    require_setting("JWT_SECRET")
    jwt_expire_minutes()
    database = get_db()
    email = str(payload.email).strip().lower()
    user_id = ObjectId()
    user = {
        "_id": user_id,
        "email": email,
        "password_hash": hash_password(payload.password),
        "name": payload.name.strip() if payload.name and payload.name.strip() else None,
    }
    try:
        database["users"].insert_one(user)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
    return _auth_response(user)


# Look up a normalized email and return one generic error for bad credentials.
@auth_router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request) -> AuthResponse:
    """Sign in with the same error message for an unknown email or wrong password."""
    _check_auth_rate_limit(request, "login")
    require_setting("JWT_SECRET")
    email = str(payload.email).strip().lower()
    user = get_db()["users"].find_one({"email": email})
    if user is None or not verify_password(
        payload.password, user.get("password_hash", "")
    ):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return _auth_response(user)


# Show the authenticated user's public profile.
@auth_router.get("/me", response_model=PublicUser)
def read_my_account(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> PublicUser:
    """Return the signed-in user's public profile only."""
    return _public_user(
        current_user["_id"],
        current_user["email"],
        current_user.get("name"),
    )
