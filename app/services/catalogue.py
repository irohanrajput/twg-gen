from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import COORDINATE_DECIMALS
from app.core.errors import InvalidInput
from app.models.catalogue import Allergen, Restaurant


def list_cities(session: Session) -> list[str]:
    return session.scalars(select(Restaurant.city).distinct().order_by(Restaurant.city)).all()


def list_allergens(session: Session) -> list[str]:
    return session.scalars(select(Allergen.code).order_by(Allergen.code)).all()


def find_cuisine(session: Session, name: str) -> str:
    cuisines = session.scalars(
        select(Restaurant.cuisine).distinct().order_by(Restaurant.cuisine)
    ).all()
    for cuisine in cuisines:
        if cuisine.lower() == name.lower():
            return cuisine
    raise InvalidInput(f"We don't have {name}. Choose from: {', '.join(cuisines)}")


def find_city(session: Session, name: str) -> tuple[str, float, float]:
    query = (
        select(Restaurant.city, func.avg(Restaurant.lat), func.avg(Restaurant.lng))
        .where(func.lower(Restaurant.city) == name.lower())
        .group_by(Restaurant.city)
    )
    row = session.execute(query).first()
    if row is None:
        raise InvalidInput(f"We don't deliver in {name}")
    city, lat, lng = row
    return city, round(lat, COORDINATE_DECIMALS), round(lng, COORDINATE_DECIMALS)


def find_allergens(session: Session, names: list[str]) -> list[Allergen]:
    allergens_by_name = {}
    for allergen in session.scalars(select(Allergen)):
        for name in [allergen.code, *allergen.aliases]:
            allergens_by_name[name] = allergen

    found = set()
    for name in names:
        key = name.lower().replace(" ", "_").replace("-", "_")
        if key not in allergens_by_name:
            codes = ", ".join(sorted({allergen.code for allergen in allergens_by_name.values()}))
            raise InvalidInput(
                f"We can't filter dishes for this allergen: {name}. We can filter: {codes}"
            )
        found.add(allergens_by_name[key])
    return list(found)
