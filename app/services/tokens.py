from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt

from app.core.config import settings
from app.core.constants import GUEST_CLAIM, GUEST_TOKEN_HOURS, JWT_ALGORITHM
from app.core.logs import log_warning

REQUIRED_CLAIMS = ["sub", "jti", "iat", "exp"]


@dataclass
class TokenClaims:
    user_id: UUID
    jti: UUID
    expires_at: datetime
    is_guest: bool


def create_token(user_id: UUID, is_guest: bool = False) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(days=settings.token_lifetime_days),
    }
    if is_guest:
        payload[GUEST_CLAIM] = True
        payload["exp"] = now + timedelta(hours=GUEST_TOKEN_HOURS)
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def read_token(token: str) -> TokenClaims | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={"require": REQUIRED_CLAIMS},
        )
        return TokenClaims(
            user_id=UUID(payload["sub"]),
            jti=UUID(payload["jti"]),
            expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            is_guest=payload.get(GUEST_CLAIM, False),
        )
    except (jwt.InvalidTokenError, ValueError) as error:
        log_warning("token_rejected", reason=type(error).__name__)
        return None
