import json
from datetime import time
from pathlib import Path

from sqlalchemy import delete, func, insert, select

from app.core.db import SessionLocal
from app.models.catalogue import Allergen, Dish, Restaurant, dish_allergens

DATA = Path("data")


def load(path):
    return json.loads(path.read_text())


def seed_restaurants(session, rows):
    for row in rows:
        opens, closes = row.pop("open_hours").split("-")
        row["opens_at"] = time.fromisoformat(opens)
        row["closes_at"] = time.fromisoformat(closes)
        session.merge(Restaurant(**row))


def seed_dishes(session, rows, aliases):
    mappings = []
    for row in rows:
        for code in row.pop("allergens"):
            mappings.append({"dish_id": row["id"], "allergen_code": code})
        session.merge(Dish(**row))

    for code in {mapping["allergen_code"] for mapping in mappings}:
        session.merge(Allergen(code=code, aliases=aliases.get(code, [])))

    session.flush()
    session.execute(delete(dish_allergens))
    session.execute(insert(dish_allergens), mappings)


def check_count(session, model, expected):
    actual = session.scalar(select(func.count()).select_from(model))
    if actual != expected:
        raise ValueError(f"Expected {expected} rows in {model.__tablename__}, got {actual}")
    print(f"Seeded {actual} {model.__tablename__}")


def seed(session, data_dir=DATA):
    restaurants = load(data_dir / "restaurants.json")
    dishes = load(data_dir / "dishes.json")
    aliases = load(data_dir / "allergen_aliases.json")

    seed_restaurants(session, restaurants)
    seed_dishes(session, dishes, aliases)
    check_count(session, Restaurant, len(restaurants))
    check_count(session, Dish, len(dishes))


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        seed(session)
