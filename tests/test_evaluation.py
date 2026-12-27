import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models.customers import Profile, User
from tests.helpers import eval_token, get_me


def test_each_request_creates_a_distinct_eval_user():
    first, second = eval_token(), eval_token()
    assert first.status_code == 200
    assert set(first.json()) == {"token"}
    me, other = get_me(first.json()["token"]).json(), get_me(second.json()["token"]).json()
    assert me["id"] != other["id"]
    assert me["is_eval"] is True
    assert me["email"] is None
    assert me["profile"] == other["profile"]
    assert me["profile"]["diet"] == "veg"
    assert me["profile"]["allergens"] == ["peanut"]
    assert me["profile"]["default_budget"] == 500


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_every_diet_is_supported(diet):
    token = eval_token(diet=diet).json()["token"]
    assert get_me(token).json()["profile"]["diet"] == diet


def test_budget_is_optional():
    token = eval_token(budget=None).json()["token"]
    assert get_me(token).json()["profile"]["default_budget"] is None


def test_address_and_coordinates_are_filled_in():
    profile = get_me(eval_token().json()["token"]).json()["profile"]
    assert profile["address"] == "City centre"
    assert (profile["city"], profile["lat"], profile["lng"]) == ("Bengaluru", 12.96801, 77.5871)


def test_rejected_request_creates_nothing(session):
    def counts():
        return [session.scalar(select(func.count()).select_from(m)) for m in (User, Profile)]

    before = counts()
    assert eval_token(allergens=["kryptonite"]).status_code == 400
    assert eval_token(diet="vegan").status_code == 422
    assert counts() == before


@pytest.mark.parametrize("credentials", [{}, {"email": "x@example.com"}, {"password_hash": "hash"}])
def test_only_eval_users_can_lack_credentials(session, credentials):
    session.add(User(is_eval=False, **credentials))
    with pytest.raises(IntegrityError, match="user_has_credentials"):
        session.flush()
    session.rollback()
