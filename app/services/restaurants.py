from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session, contains_eager, selectinload

from app.core.errors import NotFound
from app.models.catalogue import Dish, Restaurant
from app.models.users import Profile
from app.schemas.catalogue import DishOut, MenuOut, RestaurantOut
from app.services.delivery import eta_minutes
from app.services.food_safety import profile_safety_conditions


def find_restaurant(session: Session, restaurant_id: str) -> Restaurant:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise NotFound("Restaurant not found")
    return restaurant


def restaurant_fields(restaurant: Restaurant, profile: Profile) -> dict:
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "opens_at": restaurant.opens_at.isoformat(timespec="minutes"),
        "closes_at": restaurant.closes_at.isoformat(timespec="minutes"),
        "is_open": restaurant.is_open,
        "can_order": restaurant.is_open and restaurant.city == profile.city,
    }


def dish_fields(dish: Dish, eta: int | None) -> dict:
    return {
        "id": dish.id,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": [allergen.code for allergen in dish.allergens],
        "price": dish.price,
        "rating": dish.rating,
        "prep_minutes": dish.prep_minutes,
        "eta_minutes": eta,
    }


def select_dishes(
    session: Session,
    profile: Profile,
    conditions: list[ColumnElement[bool]],
    order_by: ColumnElement,
    limit: int | None = None,
    offset: int | None = None,
) -> list[tuple[Dish, int | None]]:
    query = (
        select(Dish, eta_minutes(profile))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*conditions)
        .order_by(order_by, Dish.id)
        .limit(limit)
        .offset(offset)
        .options(contains_eager(Dish.restaurant), selectinload(Dish.allergens))
    )
    return session.execute(query).all()


def count_matches(
    session: Session, column: InstrumentedAttribute, conditions: list[ColumnElement[bool]]
) -> int:
    query = (
        select(func.count(column.distinct()))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*conditions)
    )
    return session.scalar(query)


def get_restaurant(session: Session, profile: Profile, restaurant_id: str) -> RestaurantOut:
    restaurant = find_restaurant(session, restaurant_id)
    return RestaurantOut(**restaurant_fields(restaurant, profile))


def get_menu(session: Session, profile: Profile, restaurant_id: str) -> MenuOut:
    restaurant = get_restaurant(session, profile, restaurant_id)

    all_dishes = [Dish.restaurant_id == restaurant_id]
    safe_dishes = all_dishes + profile_safety_conditions(profile)

    items = []
    for dish, eta in select_dishes(session, profile, safe_dishes, Dish.name.asc()):
        items.append(DishOut(**dish_fields(dish, eta)))

    total = count_matches(session, Dish.id, all_dishes)
    return MenuOut(restaurant=restaurant, hidden_dishes=total - len(items), items=items)
