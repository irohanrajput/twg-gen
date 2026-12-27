from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from sqlalchemy import delete, func, select

from app.core.config import settings
from app.core.constants import JWT_ALGORITHM
from app.models.customers import Profile, RevokedToken, User
from tests.helpers import (
    PASSWORD,
    client,
    eval_token,
    get_me,
    login,
    logout,
    new_email,
    new_token,
    signup,
)


def make_token(user_id=None, secret=settings.jwt_secret, without=None, **changes):
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id or uuid4()),
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    payload |= changes
    payload.pop(without, None)
    return jwt.encode(payload, secret, algorithm=JWT_ALGORITHM)


def test_signup_and_login_return_working_tokens():
    email = new_email()
    response = signup(email=email)
    assert response.status_code == 201
    assert get_me(response.json()["token"]).json()["email"] == email

    response = login(email.upper())
    assert response.status_code == 200
    assert get_me(response.json()["token"]).json()["email"] == email


def test_token_has_the_required_claims():
    payload = jwt.decode(new_token(), settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    assert set(payload) == {"sub", "jti", "iat", "exp"}
    lifetime = timedelta(seconds=payload["exp"] - payload["iat"])
    assert lifetime == timedelta(days=settings.token_lifetime_days)


def test_password_is_stored_as_an_argon2_hash(session):
    email = new_email()
    signup(email=email)
    user = session.scalar(select(User).where(User.email == email))
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


def test_duplicate_email_is_rejected_and_leaves_nothing_behind(session):
    email = new_email()
    assert signup(email=email).status_code == 201
    users = session.scalar(select(func.count()).select_from(User))
    assert signup(email=email.upper()).status_code == 409
    assert session.scalar(select(func.count()).select_from(User)) == users
    assert session.scalar(select(func.count()).select_from(Profile)) == users


def test_simultaneous_signups_create_one_account():
    email = new_email()
    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda _: signup(email=email).status_code, range(5)))
    assert sorted(codes) == [201, 409, 409, 409, 409]


def test_wrong_password_and_unknown_email_look_the_same():
    email = new_email()
    signup(email=email)
    wrong = login(email, "wrong-password")
    unknown = login(new_email())
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_user_without_a_password_cannot_log_in(session):
    user_id = UUID(get_me(eval_token().json()["token"]).json()["id"])
    email = new_email()
    session.get(User, user_id).email = email
    session.commit()
    for password in ["", "None", PASSWORD]:
        assert login(email, password).status_code == 401


def test_missing_token_is_rejected():
    assert client.get("/api/users/me").status_code == 401


@pytest.mark.parametrize("token", ["fake", "a.b.c", "...", "%00", "e30.e30.e30"])
def test_malformed_tokens_are_rejected(token):
    assert get_me(token).status_code == 401


def test_tokens_with_bad_claims_are_rejected():
    user_id = get_me(new_token()).json()["id"]
    past = datetime.now(UTC) - timedelta(minutes=1)
    future = datetime.now(UTC) + timedelta(minutes=1)
    assert get_me(make_token(user_id)).status_code == 200
    bad_tokens = [
        make_token(user_id, exp=past),
        make_token(user_id, iat=future),
        make_token(user_id, secret="x" * 32),
        make_token(user_id, jti="not-a-uuid"),
        make_token(sub="not-a-uuid"),
        make_token(sub=""),
        make_token(uuid4()),
        *[make_token(user_id, without=claim) for claim in ["sub", "jti", "iat", "exp"]],
        jwt.encode({"sub": user_id}, None, algorithm="none"),
    ]
    for token in bad_tokens:
        assert get_me(token).status_code == 401


def test_token_of_a_deleted_user_is_rejected(session):
    token = new_token()
    session.execute(delete(User).where(User.id == UUID(get_me(token).json()["id"])))
    session.commit()
    assert get_me(token).status_code == 401


def test_logout_kills_only_that_token():
    email = new_email()
    first = new_token(email=email)
    second = login(email).json()["token"]
    assert logout(first).status_code == 204
    assert get_me(first).status_code == 401
    assert logout(first).status_code == 401
    assert get_me(second).status_code == 200


def test_logout_clears_expired_revocations(session):
    expired = RevokedToken(jti=uuid4(), expires_at=datetime.now(UTC) - timedelta(days=1))
    session.add(expired)
    session.commit()
    jti = expired.jti
    logout(new_token())
    session.expire_all()
    assert session.scalar(select(RevokedToken).where(RevokedToken.jti == jti)) is None
