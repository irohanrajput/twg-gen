import json
import shutil

from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text

from app.core.db import SessionLocal
from app.models.catalogue import Allergen, Dish, Restaurant, dish_allergens
from scripts.seed import DATA, load, seed
from tests.helpers import client


def dataset_mappings():
    dishes = load(DATA / "dishes.json")
    return {(dish["id"], code) for dish in dishes for code in dish["allergens"]}


def stored_mappings(session):
    return {tuple(row) for row in session.execute(select(dish_allergens))}


def test_catalogue_matches_the_dataset(session):
    assert session.scalar(select(func.count()).select_from(Restaurant)) == 120
    assert session.scalar(select(func.count()).select_from(Dish)) == 3000
    for model, filename in [(Restaurant, "restaurants.json"), (Dish, "dishes.json")]:
        ids = {row["id"] for row in load(DATA / filename)}
        assert set(session.scalars(select(model.id))) == ids
    assert stored_mappings(session) == dataset_mappings()


def test_a_dish_can_have_several_allergens(session):
    dish = session.get(Dish, "D0003")
    assert [allergen.code for allergen in dish.allergens] == ["gluten", "tree_nut"]


def test_cities_and_allergens_come_from_the_catalogue():
    assert client.get("/api/catalogue/cities").json() == [
        "Bengaluru",
        "Chennai",
        "Delhi",
        "Hyderabad",
        "Mumbai",
        "Pune",
    ]
    codes = {code for _, code in dataset_mappings()}
    assert client.get("/api/catalogue/allergens").json() == sorted(codes)


def test_new_allergen_only_needs_new_data(session, tmp_path):
    shutil.copytree(DATA, tmp_path, dirs_exist_ok=True)
    dishes = load(DATA / "dishes.json")
    dishes[0]["allergens"] = ["sesame", "peanut"]
    (tmp_path / "dishes.json").write_text(json.dumps(dishes))

    seed(session, tmp_path)
    assert session.get(Allergen, "sesame") is not None
    dish = session.get(Dish, dishes[0]["id"], populate_existing=True)
    assert [allergen.code for allergen in dish.allergens] == ["peanut", "sesame"]
    session.rollback()


def test_migration_keeps_existing_data(session):
    config = Config("alembic.ini")
    user_id = "00000000-0000-0000-0000-000000000001"
    command.downgrade(config, "e4551e948013")
    try:
        old = session.execute(text("SELECT id, unnest(allergens) FROM dishes"))
        assert {tuple(row) for row in old} == dataset_mappings()
        session.execute(text(f"INSERT INTO users (id, is_eval) VALUES ('{user_id}', true)"))
        session.execute(
            text(
                "INSERT INTO profiles (user_id, address, city, lat, lng, diet, allergens)"
                f" VALUES ('{user_id}', 'x', 'Pune', 1, 2, 'veg', '{{soy,egg}}')"
            )
        )
        session.commit()
        command.upgrade(config, "head")
        command.check(config)

        assert session.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert session.scalar(select(func.count()).select_from(Dish)) == 3000
        assert stored_mappings(session) == dataset_mappings()
        query = text(f"SELECT allergen_code FROM profile_allergens WHERE user_id = '{user_id}'")
        assert set(session.scalars(query)) == {"soy", "egg"}
    finally:
        session.rollback()
        command.upgrade(config, "head")
        with SessionLocal.begin() as fresh:
            seed(fresh)
