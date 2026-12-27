import json
from datetime import time
from pathlib import Path

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models.catalogue import Dish, Restaurant

DATA = Path("data")


def load(filename):
    return json.loads((DATA / filename).read_text())


def seed():
    # begin() commits at the end, or rolls everything back if an error is raised.
    with SessionLocal.begin() as session:
        for row in load("restaurants.json"):
            opens, closes = row.pop("open_hours").split("-")
            row["opens_at"] = time.fromisoformat(opens)
            row["closes_at"] = time.fromisoformat(closes)
            session.merge(Restaurant(**row))  # insert, or update if the id exists

        for row in load("dishes.json"):
            session.merge(Dish(**row))

        restaurants = session.scalar(select(func.count()).select_from(Restaurant))
        dishes = session.scalar(select(func.count()).select_from(Dish))
        if restaurants != 120 or dishes != 3000:
            raise ValueError(f"Expected 120 and 3000 rows, got {restaurants} and {dishes}")

    print(f"Seeded {restaurants} restaurants and {dishes} dishes")


if __name__ == "__main__":
    seed()
