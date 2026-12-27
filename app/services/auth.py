import logging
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
logger = logging.getLogger(__name__)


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
    except (jwt.InvalidTokenError, ValueError) as error:
        log_rejected_token(type(error).__name__)
        return None


def log_rejected_token(reason):
    logger.warning("token_rejected", extra={"fields": {"reason": reason}})


def authenticate(session, token):
    claims = read_token(token)
    if claims is None:
        return None
    if session.get(RevokedToken, claims.jti):
        log_rejected_token("revoked")
        return None
    user = session.get(User, claims.user_id)
    if user is None:
        log_rejected_token("unknown_user")
    return user


def signup(session, data):
    password_hash = hasher.hash(data.password)
    try:
        user = create_user(session, data, email=data.email, password_hash=password_hash)
    except IntegrityError:
        session.rollback()
        raise EmailTaken("Email is already registered") from None
    logger.info("user_signed_up", extra={"fields": {"user_id": user.id}})
    return create_token(user.id)


def login(session, email, password):
    user = session.scalar(select(User).where(User.email == email))
    if user is None or user.password_hash is None:
        logger.warning("login_failed")
        return None
    try:
        hasher.verify(user.password_hash, password)
    except VerifyMismatchError:
        logger.warning("login_failed", extra={"fields": {"user_id": user.id}})
        return None
    logger.info("user_logged_in", extra={"fields": {"user_id": user.id}})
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
    logger.info("user_logged_out", extra={"fields": {"user_id": claims.user_id}})


def create_eval_token(session, data):
    profile = ProfileIn(
        address=EVAL_ADDRESS,
        city=data.city,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
    )
    user = create_user(session, profile, is_eval=True)
    logger.info("eval_user_created", extra={"fields": {"user_id": user.id}})
    return create_token(user.id)
