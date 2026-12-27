from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.constants import EVAL_ADDRESS, JWT_ALGORITHM
from app.core.errors import EmailTaken
from app.models.customers import RevokedToken, User
from app.schemas import ProfileIn
from app.services.profiles import create_user

REQUIRED_CLAIMS = ["sub", "jti", "iat", "exp"]

hasher = PasswordHasher()


@dataclass(frozen=True)
class TokenClaims:
    user_id: UUID
    jti: UUID
    expires_at: datetime


def create_token(user_id):
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(days=settings.token_lifetime_days),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def read_token(token):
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
        )
    except (jwt.InvalidTokenError, ValueError):
        return None


def authenticate(session, token):
    claims = read_token(token)
    if claims is None or session.get(RevokedToken, claims.jti):
        return None
    return session.get(User, claims.user_id)


def signup(session, data):
    password_hash = hasher.hash(data.password)
    try:
        user = create_user(session, data, email=data.email, password_hash=password_hash)
    except IntegrityError:
        session.rollback()
        raise EmailTaken("Email is already registered") from None
    return create_token(user.id)


def login(session, email, password):
    user = session.scalar(select(User).where(User.email == email))
    if user is None or user.password_hash is None:
        return None
    try:
        hasher.verify(user.password_hash, password)
    except VerifyMismatchError:
        return None
    return create_token(user.id)


def logout(session, token):
    claims = read_token(token)
    session.execute(delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(UTC)))
    session.execute(
        insert(RevokedToken)
        .values(jti=claims.jti, expires_at=claims.expires_at)
        .on_conflict_do_nothing()
    )
    session.commit()


def create_eval_token(session, data):
    profile = ProfileIn(
        address=EVAL_ADDRESS,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
    )
    user = create_user(session, profile, is_eval=True)
    return create_token(user.id)
