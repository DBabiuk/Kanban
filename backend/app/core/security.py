import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__truncate_error=False,  # passlib 1.7.4 + bcrypt 4.x compatibility
)


# ── Passwords ──────────────────────────────────────────────────────────────
# bcrypt truncates at 72 bytes; pre-hash with SHA-256 so any password length
# is safe (SHA-256 hex digest is always 64 bytes — well within the limit).
# This is the same approach used by Dropbox et al.

def _prehash(plain: str) -> str:
    return hashlib.sha256(plain.encode()).hexdigest()


def hash_password(plain: str) -> str:
    return pwd_context.hash(_prehash(plain))


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(_prehash(plain), hashed)


# ── Access JWT ─────────────────────────────────────────────────────────────

def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": subject, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> str:
    """Returns subject (user_id) or raises JWTError."""
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    if payload.get("type") != "access":
        raise JWTError("Invalid token type")
    sub: str = payload.get("sub")
    if sub is None:
        raise JWTError("Missing subject")
    return sub


# ── Refresh tokens ─────────────────────────────────────────────────────────

def generate_refresh_token() -> str:
    """Returns a cryptographically secure random URL-safe string."""
    return secrets.token_urlsafe(64)


def hash_refresh_token(raw_token: str) -> str:
    """SHA-256 hash — stored in DB, never the raw value."""
    return hashlib.sha256(raw_token.encode()).hexdigest()


def refresh_token_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
