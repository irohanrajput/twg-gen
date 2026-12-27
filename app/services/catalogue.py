from sqlalchemy import func, select, and_, true, case, cast, Integer
from math import radians, cos

from app.core.constants import COORDINATE_DECIMALS, EARTH_RADIUS_KM, DELIVERY_SPEED_KMH, MINUTES_PER_HOUR, Diet, VegType
from app.core.errors import InvalidProfile
from app.models.catalogue import Allergen, Restaurant, Dish


def list_cities(session):
    return session.scalars(select(Restaurant.city).distinct().order_by(Restaurant.city)).all()


def list_allergens(session):
    return session.scalars(select(Allergen.code).order_by(Allergen.code)).all()


def find_city(session, name):
    query = (
        select(Restaurant.city, func.avg(Restaurant.lat), func.avg(Restaurant.lng))
        .where(func.lower(Restaurant.city) == name.lower())
        .group_by(Restaurant.city)
    )
    row = session.execute(query).first()
    if row is None:
        raise InvalidProfile(f"We don't deliver in {name}")
    city, lat, lng = row
    return city, round(lat, COORDINATE_DECIMALS), round(lng, COORDINATE_DECIMALS)


def find_allergens(session, names):
    allergens_by_name = {}
    for allergen in session.scalars(select(Allergen)):
        for name in [allergen.code, *allergen.aliases]:
            allergens_by_name[name] = allergen

    found = set()
    for name in names:
        key = name.lower().replace(" ", "_").replace("-", "_")
        if key not in allergens_by_name:
            raise InvalidProfile(f"We can't filter dishes for this allergen: {name}")
        found.add(allergens_by_name[key])
    return list(found)
