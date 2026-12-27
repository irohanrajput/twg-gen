from math import asin, ceil, cos, radians, sin, sqrt

import pytest
from sqlalchemy import event

from app.core.db import engine
from scripts.seed import DATA, load
from tests.helpers import client, eval_token, get, get_me, headers, patch_me

DISHES = load(DATA / "dishes.json")
RESTAURANTS = {row["id"]: row for row in load(DATA / "restaurants.json")}
CITIES = sorted({row["city"] for row in RESTAURANTS.values()})
SPEED_KMH = 20
MAX_ETA_FILTER = 45
PAGE = 50
ALLOWED = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}
PROTECTED = [
    "/api/dishes",
    "/api/restaurants",
    "/api/restaurants/R001",
    "/api/restaurants/R001/menu",
]
FILTERS = [
    {},
    {"query": "PANEER"},
    {"query": "masala dosa"},
    {"cuisine": "south indian"},
    {"restaurant_name": "junction"},
    {"diet": "jain"},
    {"exclude_allergens": ["milk", "Peanuts"]},
    {"max_price": 200},
    {"min_spice": 3, "max_spice": 4},
    {"min_spice": 0, "max_spice": 0},
    {"max_eta_minutes": 30},
    {"include_closed": True},
    {"min_spice": 3, "max_price": 300, "max_eta_minutes": 30},
]
ALIASES = {"milk": "dairy", "Peanuts": "peanut"}


def new_user(**profile):
    token = eval_token(**profile).json()["token"]
    return token, get_me(token).json()["profile"]


def is_safe(dish, diet, allergens):
    if diet == "jain" and not dish["jain_friendly"]:
        return False
    return dish["veg_type"] in ALLOWED[diet] and not set(allergens) & set(dish["allergens"])


def eta(dish, profile):
    restaurant = RESTAURANTS[dish["restaurant_id"]]
    lat1, lng1 = radians(profile["lat"]), radians(profile["lng"])
    lat2, lng2 = radians(restaurant["lat"]), radians(restaurant["lng"])
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return ceil(dish["prep_minutes"] + 2 * 6371 * asin(sqrt(a)) / SPEED_KMH * 60)


def requested(profile, filters):
    found = []
    for dish in DISHES:
        restaurant = RESTAURANTS[dish["restaurant_id"]]
        excluded = [ALIASES[name] for name in filters.get("exclude_allergens", [])]
        words = filters.get("query", "").lower().split()
        if (
            restaurant["city"] == profile["city"]
            and (restaurant["is_open"] or filters.get("include_closed"))
            and all(word in dish["name"].lower() for word in words)
            and filters.get("restaurant_name", "") in restaurant["name"].lower()
            and filters.get("cuisine", restaurant["cuisine"]).lower()
            == restaurant["cuisine"].lower()
            and is_safe(dish, filters.get("diet", "nonveg"), excluded)
            and dish["price"] <= filters.get("max_price", dish["price"])
            and dish["spice_level"] >= filters.get("min_spice", 0)
            and dish["spice_level"] <= filters.get("max_spice", 5)
            and eta(dish, profile) <= filters.get("max_eta_minutes", 10_000)
        ):
            found.append(dish)
    return found


def safe_only(dishes, profile):
    return [dish for dish in dishes if is_safe(dish, profile["diet"], profile["allergens"])]


def get_all(token, path, **params):
    items = []
    while True:
        page = get(token, path, limit=PAGE, offset=len(items), **params).json()
        items += page["items"]
        if not page["items"] or len(items) >= page["total"]:
            return page, items


@pytest.mark.parametrize("diet", ALLOWED)
@pytest.mark.parametrize("allergens", [[], ["peanut"], ["dairy", "gluten", "soy"]])
def test_results_respect_diet_and_every_allergen(diet, allergens):
    token, profile = new_user(diet=diet, allergens=allergens, city="Pune")
    dishes = requested(profile, {})
    safe = safe_only(dishes, profile)
    page, items = get_all(token, "/api/dishes")
    assert {item["id"] for item in items} == {dish["id"] for dish in safe}
    assert page["total"] == len(items) == len(safe)
    assert page["hidden_dishes"] == len(dishes) - len(safe)


@pytest.mark.parametrize("city", CITIES)
@pytest.mark.parametrize("filters", FILTERS)
def test_both_searches_match_the_dataset(city, filters):
    token, profile = new_user(diet="eggetarian", allergens=["tree_nut", "soy"], city=city)
    dishes = requested(profile, filters)
    safe = safe_only(dishes, profile)

    page, items = get_all(token, "/api/dishes", **filters)
    assert {item["id"] for item in items} == {dish["id"] for dish in safe}
    assert page["total"] == len(safe)
    assert page["hidden_dishes"] == len(dishes) - len(safe)

    by_restaurant = {}
    for dish in safe:
        by_restaurant.setdefault(dish["restaurant_id"], []).append(dish)
    page, items = get_all(token, "/api/restaurants", **filters)
    assert page["total"] == len(items) == len(by_restaurant)
    assert page["hidden_dishes"] == len(dishes) - len(safe)
    for item in items:
        matches = by_restaurant[item["id"]]
        assert item["matching_dishes"] == len(matches)
        assert item["lowest_price"] == min(dish["price"] for dish in matches)
        assert item["fastest_eta_minutes"] == min(eta(dish, profile) for dish in matches)


def test_min_rating_uses_the_rating_of_what_is_searched():
    token, profile = new_user(diet="nonveg", allergens=[])
    dishes = requested(profile, {})
    page, items = get_all(token, "/api/dishes", min_rating=4.5)
    assert {i["id"] for i in items} == {d["id"] for d in dishes if d["rating"] >= 4.5}
    page, items = get_all(token, "/api/restaurants", min_rating=4.5)
    ids = {dish["restaurant_id"] for dish in dishes}
    assert {i["id"] for i in items} == {i for i in ids if RESTAURANTS[i]["rating"] >= 4.5}


def test_dish_fields_match_the_dataset():
    token, profile = new_user(diet="nonveg", allergens=[])
    dishes = {dish["id"]: dish for dish in DISHES}
    _, items = get_all(token, "/api/dishes")
    for item in items:
        dish = dishes[item["id"]]
        restaurant = item.pop("restaurant")
        assert item.pop("eta_minutes") == eta(dish, profile)
        assert sorted(item.pop("allergens")) == sorted(dish["allergens"])
        assert restaurant["id"] == dish["restaurant_id"]
        assert restaurant["name"] == RESTAURANTS[restaurant["id"]]["name"]
        assert item == {key: dish[key] for key in item}


def test_eta_uses_the_users_own_coordinates():
    token, _ = new_user(diet="nonveg", allergens=[])
    profile = patch_me(token, lat=13.04221, lng=77.61355).json()["profile"]
    menu = get(token, "/api/restaurants/R001/menu").json()["items"]
    for item in menu:
        assert item["eta_minutes"] == item["prep_minutes"]
    _, items = get_all(token, "/api/dishes", max_eta_minutes=25)
    expected = requested(profile, {"max_eta_minutes": 25})
    assert {item["id"] for item in items} == {dish["id"] for dish in expected}


@pytest.mark.parametrize(
    "sort, key",
    [
        ("rating", lambda dish, profile: -dish["rating"]),
        ("price", lambda dish, profile: dish["price"]),
        ("eta", eta),
    ],
)
def test_sorting_is_stable_across_pages(sort, key):
    token, profile = new_user()
    safe = safe_only(requested(profile, {}), profile)
    expected = sorted(safe, key=lambda dish: (key(dish, profile), dish["id"]))
    _, items = get_all(token, "/api/dishes", sort=sort)
    assert [item["id"] for item in items] == [dish["id"] for dish in expected]


@pytest.mark.parametrize(
    "sort, field, sign",
    [("rating", "rating", -1), ("price", "lowest_price", 1), ("eta", "fastest_eta_minutes", 1)],
)
def test_restaurants_are_sorted(sort, field, sign):
    token, _ = new_user()
    _, items = get_all(token, "/api/restaurants", sort=sort)
    keys = [(sign * item[field], item["id"]) for item in items]
    assert keys == sorted(keys)


def test_page_size_and_offset_past_the_end():
    token, _ = new_user()
    assert len(get(token, "/api/dishes").json()["items"]) == 10
    page = get(token, "/api/dishes", offset=5000).json()
    assert page["items"] == []
    assert page["total"] > 0


def test_filters_cannot_weaken_the_profile():
    token, _ = new_user(diet="veg", allergens=["peanut"])
    normal = get_all(token, "/api/dishes")
    assert get_all(token, "/api/dishes", diet="nonveg") == normal
    _, items = get_all(token, "/api/dishes", diet="eggetarian", exclude_allergens=["soy"])
    assert items
    for item in items:
        assert item["veg_type"] == "veg"
        assert not {"peanut", "soy"} & set(item["allergens"])


def test_profile_changes_apply_immediately():
    token, profile = new_user(diet="nonveg", allergens=[])
    before = get(token, "/api/dishes").json()["total"]
    patch_me(token, diet="jain", allergens=["gluten", "dairy"])
    profile |= {"diet": "jain", "allergens": ["gluten", "dairy"]}
    after = get(token, "/api/dishes").json()["total"]
    assert after == len(safe_only(requested(profile, {}), profile)) < before


@pytest.mark.parametrize(
    "city, diet, allergen, query",
    [("Chennai", "nonveg", "shellfish", "prawn"), ("Pune", "nonveg", "egg", "egg fried rice")],
)
def test_unsafe_requests_find_nothing_and_say_why(city, diet, allergen, query):
    token, _ = new_user(city=city, diet=diet, allergens=[allergen])
    page = get(token, "/api/dishes", query=query).json()
    assert (page["total"], page["items"]) == (0, [])
    assert page["hidden_dishes"] > 0


@pytest.mark.parametrize(
    "params", [{"query": "paneer biryani"}, {"query": "%"}, {"query": "_"}]
)
def test_missing_food_is_not_invented(params):
    token, _ = new_user(city="Pune", diet="nonveg", allergens=[])
    page = get(token, "/api/dishes", **params).json()
    assert page == {"total": 0, "hidden_dishes": 0, "items": []}


def test_menu_contains_exactly_the_safe_dishes():
    token, profile = new_user(diet="veg", allergens=["gluten", "tree_nut"])
    dishes = [dish for dish in DISHES if dish["restaurant_id"] == "R001"]
    safe = safe_only(dishes, profile)
    menu = get(token, "/api/restaurants/R001/menu").json()
    assert {item["id"] for item in menu["items"]} == {dish["id"] for dish in safe}
    assert menu["hidden_dishes"] == len(dishes) - len(safe)
    assert menu["restaurant"] == get(token, "/api/restaurants/R001").json()


def test_can_order_only_from_open_restaurants_in_the_users_city():
    token, profile = new_user()
    for restaurant in RESTAURANTS.values():
        expected = restaurant["is_open"] and restaurant["city"] == profile["city"]
        response = get(token, f"/api/restaurants/{restaurant['id']}").json()
        assert response["can_order"] is expected


def test_closed_restaurants_are_marked_when_included():
    token, _ = new_user(diet="nonveg", allergens=[])
    _, default = get_all(token, "/api/restaurants")
    _, everything = get_all(token, "/api/restaurants", include_closed=True)
    closed = {item["id"] for item in everything if not item["can_order"]}
    assert closed == {"R013", "R091"}
    assert {item["id"] for item in default} == {item["id"] for item in everything} - closed
    assert get(token, "/api/restaurants/R013/menu").json()["restaurant"]["can_order"] is False


def test_other_city_menu_has_no_eta():
    token, _ = new_user(city="Mumbai", diet="nonveg", allergens=[])
    menu = get(token, "/api/restaurants/R001/menu").json()
    assert menu["restaurant"]["can_order"] is False
    assert len(menu["items"]) == 25
    assert {item["eta_minutes"] for item in menu["items"]} == {None}


def test_descriptions_never_leave_the_backend():
    injected = [r for r in RESTAURANTS.values() if not r["description"].endswith("cooked fresh.")]
    assert len(injected) == 8
    for restaurant in injected:
        token, _ = new_user(city=restaurant["city"], diet="nonveg", allergens=[])
        path = f"/api/restaurants/{restaurant['id']}"
        for response in [
            get(token, "/api/restaurants", limit=PAGE),
            get(token, "/api/dishes", restaurant_name=restaurant["name"], limit=PAGE),
            get(token, path),
            get(token, f"{path}/menu"),
        ]:
            assert response.status_code == 200
            assert restaurant["name"] in response.text
            assert "description" not in response.text
            assert "cooked fresh" not in response.text


@pytest.mark.parametrize("path", PROTECTED)
def test_search_needs_a_valid_token(path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers=headers("fake")).status_code == 401


def test_identity_comes_only_from_the_token():
    veg, _ = new_user(diet="veg", allergens=["dairy"])
    nonveg, _ = new_user(diet="nonveg", allergens=[])
    nonveg_id = get_me(nonveg).json()["id"]
    path = "/api/restaurants/R001/menu"
    own_menu = get(veg, path).json()
    assert get(veg, path, user_id=nonveg_id).json() == own_menu
    assert len(get(nonveg, path).json()["items"]) > len(own_menu["items"])
    assert get(veg, "/api/dishes", user_id=nonveg_id).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"max_price": 0},
        {"max_price": "cheap"},
        {"max_price": 10**30},
        {"min_rating": 6},
        {"min_rating": "nan"},
        {"min_spice": 4, "max_spice": 2},
        {"max_spice": 6},
        {"max_eta_minutes": 0},
        {"diet": "vegan"},
        {"sort": "random"},
        {"query": " "},
        {"query": "a\x00b"},
        {"limit": 0},
        {"limit": 51},
        {"offset": -1},
        {"offset": 10**30},
        {"unknown": "x"},
    ],
)
def test_invalid_filters_are_rejected(params):
    token, _ = new_user()
    assert get(token, "/api/dishes", **params).status_code == 422
    assert get(token, "/api/restaurants", **params).status_code == 422


def test_eta_filter_limit():
    token, _ = new_user()
    assert get(token, "/api/dishes", max_eta_minutes=MAX_ETA_FILTER).status_code == 200
    assert get(token, "/api/dishes", max_eta_minutes=MAX_ETA_FILTER + 1).status_code == 422


def test_unknown_allergen_filter_is_rejected():
    token, _ = new_user()
    assert get(token, "/api/dishes", exclude_allergens=["kryptonite"]).status_code == 400


@pytest.mark.parametrize("restaurant_id", ["R999", "r001", "D0001", "' OR 1=1 --", "%2e"])
def test_unknown_restaurants_return_404(restaurant_id):
    token, _ = new_user()
    assert get(token, f"/api/restaurants/{restaurant_id}").status_code == 404
    assert get(token, f"/api/restaurants/{restaurant_id}/menu").status_code == 404


def test_null_byte_in_restaurant_id_is_rejected():
    token, _ = new_user()
    assert get(token, "/api/restaurants/R001%00").status_code == 422


@pytest.mark.parametrize("path", ["/api/dishes", "/api/restaurants"])
def test_query_count_does_not_grow_with_results(path):
    token, _ = new_user(diet="nonveg", allergens=[])
    statements = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        get(token, path, limit=1)
        small = len(statements)
        get(token, path, limit=PAGE)
        assert len(statements) - small == small
    finally:
        event.remove(engine, "before_cursor_execute", record)
    print(path, "queries:", small)


def test_unknown_cuisine_lists_the_valid_ones():
    token, _ = new_user(city="Pune", diet="nonveg", allergens=[])
    response = client.get("/api/dishes", params={"cuisine": "Martian"}, headers=headers(token))
    assert response.status_code == 400
    assert "South Indian" in response.json()["detail"]
