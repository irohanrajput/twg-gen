from sqlalchemy import and_, func, select, true

from app.core.constants import COORDINATE_DECIMALS, Diet, VegType
from app.core.errors import InvalidProfile
from app.models.catalogue import Allergen, Dish, Restaurant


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


def diet_condition(diet):

    if diet == Diet.VEG:
        return Dish.veg_type == VegType.VEG

    if diet == Diet.JAIN:
        return and_(
            Dish.veg_type == VegType.VEG,
            Dish.jain_friendly.is_(True),
        )

    if diet == Diet.EGGETARIAN:
        return Dish.veg_type.in_(
            [
                VegType.VEG,
                VegType.EGG,
            ]
        )

    if diet == Diet.NONVEG:
        return true()

    raise InvalidProfile("Invalid diet")


def without_allergens(allergens):

    codes = []

    for each_allergen in allergens:
        codes.append(each_allergen.code)

    if not codes:
        return true()

    # excludingg dishes containing any blocked allergen.
    return ~Dish.allergens.any(Allergen.code.in_(codes))


def safe_for(profile):

    conditions = []

    conditions.append(diet_condition(profile.diet))

    conditions.append(without_allergens(profile.allergens))

    return conditions
