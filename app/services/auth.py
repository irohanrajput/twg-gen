from datetime import UTC, datetime

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import GUEST_REFUSED
from app.core.errors import EmailTaken, NotAllowed
from app.core.logs import log_event, log_warning
from app.models.users import RevokedToken, User
from app.schemas.auth import SignupIn
from app.services.tokens import create_token, read_token
from app.services.users import create_user

hasher = PasswordHasher()


def authenticate(session: Session, token: str, allow_guest: bool = False) -> User | None:
    claims = read_token(token)
    if claims is None:
        return None

    if claims.is_guest and not allow_guest:
        log_warning("guest_refused", user_id=claims.user_id)
        raise NotAllowed(GUEST_REFUSED)

    if session.get(RevokedToken, claims.jti):
        log_warning("token_rejected", reason="revoked")
        return None

    user = session.get(User, claims.user_id)
    if user is None:
        log_warning("token_rejected", reason="unknown_user")
    return user


def signup(session: Session, data: SignupIn) -> str:
    password_hash = hasher.hash(data.password)
    try:
        user = create_user(session, data, email=data.email, password_hash=password_hash)
    except IntegrityError:
        session.rollback()
        raise EmailTaken("Email is already registered") from None

    log_event("user_signed_up", user_id=user.id)
    return create_token(user.id)


def login(session: Session, email: str, password: str) -> str | None:
    user = session.scalar(select(User).where(User.email == email))
    if user is None or user.password_hash is None:
        log_warning("login_failed")
        return None

    try:
        hasher.verify(user.password_hash, password)
    except VerifyMismatchError:
        log_warning("login_failed", user_id=user.id)
        return None

    log_event("user_logged_in", user_id=user.id)
    return create_token(user.id)


def share_cart(user: User) -> str:
    log_event("cart_shared", user_id=user.id)
    return create_token(user.id, is_guest=True)


def logout(session: Session, token: str) -> None:
    claims = read_token(token)
    session.execute(delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(UTC)))
    session.execute(
        insert(RevokedToken)
        .values(jti=claims.jti, expires_at=claims.expires_at)
        .on_conflict_do_nothing()
    )
    session.commit()
    log_event("user_logged_out", user_id=claims.user_id)
