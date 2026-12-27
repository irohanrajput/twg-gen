from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.helpers import client, eval_token, get_me, headers, new_token, patch_me, signup


def test_signup_creates_the_profile():
    token = new_token(lat=12.97, lng=77.59, default_budget=400)
    me = get_me(token).json()
    assert set(me) == {"id", "email", "is_eval", "profile"}
    assert me["is_eval"] is False
    assert me["profile"] == {
        "address": "12 MG Road",
        "city": "Bengaluru",
        "lat": 12.97,
        "lng": 77.59,
        "diet": "veg",
        "allergens": ["dairy", "peanut"],
        "default_budget": 400,
        "likes": None,
    }


def test_patch_changes_only_what_was_sent():
    token = new_token(default_budget=400)
    before = get_me(token).json()["profile"]
    response = patch_me(token, diet="jain", allergens=["soy", "gluten", "egg"])
    assert response.status_code == 200
    expected = before | {"diet": "jain", "allergens": ["egg", "gluten", "soy"]}
    assert response.json()["profile"] == expected
    assert get_me(token).json()["profile"] == expected


def test_patch_can_clear_allergens_and_budget():
    token = new_token(default_budget=400)
    profile = patch_me(token, allergens=[], default_budget=None).json()["profile"]
    assert profile["allergens"] == []
    assert profile["default_budget"] is None


def test_moving_city_moves_the_coordinates():
    token = new_token(lat=12.97, lng=77.59)
    same_city = patch_me(token, city="bengaluru").json()["profile"]
    assert (same_city["city"], same_city["lat"], same_city["lng"]) == ("Bengaluru", 12.97, 77.59)
    moved = patch_me(token, city="Mumbai").json()["profile"]
    eval_profile = get_me(eval_token(city="Mumbai").json()["token"]).json()["profile"]
    assert (moved["lat"], moved["lng"]) == (eval_profile["lat"], eval_profile["lng"])
    exact = patch_me(token, city="Pune", lat=18.5, lng=73.8).json()["profile"]
    assert (exact["city"], exact["lat"], exact["lng"]) == ("Pune", 18.5, 73.8)


def test_allergen_aliases_are_normalized():
    names = ["Peanuts", "groundnut", "tree nuts", "Tree-Nut", "milk", "prawns"]
    profile = get_me(new_token(allergens=names)).json()["profile"]
    assert profile["allergens"] == ["dairy", "peanut", "shellfish", "tree_nut"]


def test_unknown_city_and_allergen_are_rejected():
    token = new_token()
    before = get_me(token).json()
    for change in [{"city": "Atlantis"}, {"allergens": ["peanut", "kryptonite"]}]:
        assert signup(**change).status_code == 400
        assert eval_token(**change).status_code == 400
        assert patch_me(token, diet="nonveg", **change).status_code == 400
    assert get_me(token).json() == before


@pytest.mark.parametrize(
    "change",
    [
        {"lat": 91, "lng": 77},
        {"lat": 12, "lng": -181},
        {"lat": 12},
        {"diet": "vegan"},
        {"diet": None},
        {"address": "  "},
        {"address": "a\x00b"},
        {"allergens": None},
        {"default_budget": 0},
        {"user_id": "someone-else"},
        {"alergens": ["egg"]},
    ],
)
def test_invalid_values_are_rejected(change):
    assert signup(**change).status_code == 422
    assert patch_me(new_token(), **change).status_code == 422


def test_users_cannot_reach_each_other():
    token_a, token_b = new_token(address="A street"), new_token(address="B street")
    b_before = get_me(token_b).json()

    response = client.get(f"/api/users/me?user_id={b_before['id']}", headers=headers(token_a))
    assert response.json()["profile"]["address"] == "A street"
    response = client.patch(
        f"/api/users/me?user_id={b_before['id']}",
        headers=headers(token_a),
        json={"address": "A new street", "allergens": []},
    )
    assert response.json()["profile"]["address"] == "A new street"
    assert patch_me(token_a, user_id=b_before["id"], address="hacked").status_code == 422
    assert client.get(f"/api/users/{b_before['id']}", headers=headers(token_a)).status_code == 404
    assert get_me(token_b).json() == b_before


def test_concurrent_requests_keep_their_own_identity():
    tokens = {address: new_token(address=address) for address in ["A", "B", "C", "D"]}

    def fetch(address):
        return address, get_me(tokens[address]).json()["profile"]["address"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        for expected, actual in pool.map(fetch, list(tokens) * 25):
            assert actual == expected
