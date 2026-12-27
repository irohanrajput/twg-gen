from sqlalchemy import ColumnElement, and_, not_, true

from app.core.constants import Diet, VegType
from app.core.errors import InvalidInput
from app.models.catalogue import Allergen, Dish
from app.models.users import Profile


def diet_condition(diet: str) -> ColumnElement[bool]:
    if diet == Diet.VEG:
        return Dish.veg_type == VegType.VEG

    if diet == Diet.JAIN:
        return and_(Dish.veg_type == VegType.VEG, Dish.jain_friendly.is_(True))

    if diet == Diet.EGGETARIAN:
        return Dish.veg_type.in_([VegType.VEG, VegType.EGG])

    if diet == Diet.NONVEG:
        return true()

    raise InvalidInput("Invalid diet")


def without_allergens(allergens: list[Allergen]) -> ColumnElement[bool]:
    codes = [allergen.code for allergen in allergens]
    if not codes:
        return true()

    # Exclude dishes containing any blocked allergen.
    return not_(Dish.allergens.any(Allergen.code.in_(codes)))


def profile_safety_conditions(profile: Profile) -> list[ColumnElement[bool]]:
    return [diet_condition(profile.diet), without_allergens(profile.allergens)]
