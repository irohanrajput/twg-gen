from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.constants import TOP_DISHES, SortBy
from app.core.logs import log_event
from app.models.catalogue import Dish, Restaurant
from app.models.users import Profile
from app.schemas.catalogue import (
    DishMatch,
    DishPage,
    RestaurantMatch,
    RestaurantOut,
    RestaurantPage,
    SearchFilters,
    TopDish,
)
from app.services.catalogue import find_allergens, find_cuisine
from app.services.delivery import eta_minutes
from app.services.food_safety import (
    diet_condition,
    profile_safety_conditions,
    without_allergens,
)
from app.services.restaurants import (
    count_matches,
    dish_fields,
    restaurant_fields,
    select_dishes,
)


def search_conditions(
    session: Session,
    profile: Profile,
    filters: SearchFilters,
    rating_column: InstrumentedAttribute,
) -> list[ColumnElement[bool]]:
    # Only search restaurants in the user's city.
    conditions = [Restaurant.city == profile.city]

    if not filters.include_closed:
        conditions.append(Restaurant.is_open.is_(True))

    if filters.query:
        for word in filters.query.split():
            conditions.append(Dish.name.icontains(word, autoescape=True))

    if filters.restaurant_name:
        conditions.append(Restaurant.name.icontains(filters.restaurant_name, autoescape=True))

    if filters.cuisine:
        conditions.append(Restaurant.cuisine == find_cuisine(session, filters.cuisine))

    if filters.diet:
        conditions.append(diet_condition(filters.diet))

    if filters.exclude_allergens:
        allergens = find_allergens(session, filters.exclude_allergens)
        conditions.append(without_allergens(allergens))

    if filters.max_price is not None:
        conditions.append(Dish.price <= filters.max_price)

    if filters.min_rating is not None:
        conditions.append(rating_column >= filters.min_rating)

    if filters.min_spice is not None:
        conditions.append(Dish.spice_level >= filters.min_spice)

    if filters.max_spice is not None:
        conditions.append(Dish.spice_level <= filters.max_spice)

    if filters.max_eta_minutes is not None:
        conditions.append(eta_minutes(profile) <= filters.max_eta_minutes)

    return conditions


def log_search(event: str, filters: SearchFilters, total: int, hidden_dishes: int) -> None:
    filters_used = sorted(filters.model_dump(exclude_defaults=True))
    log_event(event, filters=filters_used, total=total, hidden_dishes=hidden_dishes)


def search_dishes(session: Session, profile: Profile, filters: SearchFilters) -> DishPage:
    conditions = search_conditions(session, profile, filters, Dish.rating)

    # Add mandatory restrictions from the user profile.
    safe_conditions = conditions + profile_safety_conditions(profile)

    if filters.sort == SortBy.PRICE:
        order_by = Dish.price.asc()
    elif filters.sort == SortBy.ETA:
        order_by = eta_minutes(profile).asc()
    else:
        order_by = Dish.rating.desc()

    rows = select_dishes(session, profile, safe_conditions, order_by, filters.limit, filters.offset)

    items = []
    for dish, eta in rows:
        restaurant = RestaurantOut(**restaurant_fields(dish.restaurant, profile))
        items.append(DishMatch(**dish_fields(dish, eta), restaurant=restaurant))

    total = count_matches(session, Dish.id, safe_conditions)
    hidden_dishes = count_matches(session, Dish.id, conditions) - total

    log_search("dishes_searched", filters, total, hidden_dishes)
    return DishPage(total=total, hidden_dishes=hidden_dishes, items=items)


def find_top_dishes(
    session: Session,
    profile: Profile,
    conditions: list[ColumnElement[bool]],
    restaurant_ids: list[str],
) -> dict[str, list[TopDish]]:
    in_these_restaurants = conditions + [Dish.restaurant_id.in_(restaurant_ids)]
    top_dishes = {restaurant_id: [] for restaurant_id in restaurant_ids}

    for dish, eta in select_dishes(session, profile, in_these_restaurants, Dish.rating.desc()):
        dishes = top_dishes[dish.restaurant_id]
        if len(dishes) < TOP_DISHES:
            dishes.append(TopDish(id=dish.id, name=dish.name, price=dish.price, eta_minutes=eta))
    return top_dishes


def search_restaurants(
    session: Session, profile: Profile, filters: SearchFilters
) -> RestaurantPage:
    conditions = search_conditions(session, profile, filters, Restaurant.rating)
    safe_conditions = conditions + profile_safety_conditions(profile)

    lowest_price = func.min(Dish.price)
    fastest_eta = func.min(eta_minutes(profile))

    if filters.sort == SortBy.PRICE:
        order_by = lowest_price.asc()
    elif filters.sort == SortBy.ETA:
        order_by = fastest_eta.asc()
    else:
        order_by = Restaurant.rating.desc()

    query = (
        select(Restaurant, func.count(Dish.id), lowest_price, fastest_eta)
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*safe_conditions)
        .group_by(Restaurant.id)
        .order_by(order_by, Restaurant.id)
        .limit(filters.limit)
        .offset(filters.offset)
    )

    rows = session.execute(query).all()
    restaurant_ids = [restaurant.id for restaurant, *_ in rows]
    top_dishes = find_top_dishes(session, profile, safe_conditions, restaurant_ids)

    items = []
    for restaurant, dish_count, price, eta in rows:
        items.append(
            RestaurantMatch(
                **restaurant_fields(restaurant, profile),
                matching_dishes=dish_count,
                lowest_price=price,
                fastest_eta_minutes=eta,
                top_dishes=top_dishes[restaurant.id],
            )
        )

    total = count_matches(session, Restaurant.id, safe_conditions)
    all_dishes = count_matches(session, Dish.id, conditions)
    safe_dishes = count_matches(session, Dish.id, safe_conditions)
    hidden_dishes = all_dishes - safe_dishes

    log_search("restaurants_searched", filters, total, hidden_dishes)
    return RestaurantPage(total=total, hidden_dishes=hidden_dishes, items=items)
