import logging

from sqlalchemy import and_, func, select, true
from sqlalchemy.orm import contains_eager, selectinload

from app.core.constants import COORDINATE_DECIMALS, Diet, SortBy, VegType
from app.core.errors import InvalidProfile, NotFound
from app.models.catalogue import Allergen, Dish, Restaurant
from app.schemas import (
    DishMatch,
    DishOut,
    DishPage,
    MenuOut,
    RestaurantMatch,
    RestaurantOut,
    RestaurantPage,
)
from app.services.delivery import eta_minutes

logger = logging.getLogger(__name__)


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

    # Exclude dishes containing any blocked allergen.
    return ~Dish.allergens.any(Allergen.code.in_(codes))


def safe_for(profile):
    return [diet_condition(profile.diet), without_allergens(profile.allergens)]


def filter_conditions(
    session,
    profile,
    filters,
    rating_column,
):
    conditions = []

    # Only search restaurants in the user's city.
    conditions.append(Restaurant.city == profile.city)

    if not filters.include_closed:
        conditions.append(Restaurant.is_open.is_(True))

    if filters.query:
        for each_word in filters.query.split():
            conditions.append(Dish.name.icontains(each_word, autoescape=True))

    if filters.restaurant_name:
        conditions.append(
            Restaurant.name.icontains(
                filters.restaurant_name,
                autoescape=True,
            )
        )

    if filters.cuisine:
        conditions.append(func.lower(Restaurant.cuisine) == filters.cuisine.lower())

    if filters.diet:
        conditions.append(diet_condition(filters.diet))

    if filters.exclude_allergens:
        allergens = find_allergens(
            session,
            filters.exclude_allergens,
        )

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


def count_matches(session, column, conditions):

    query = (
        select(func.count(column.distinct()))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*conditions)
    )

    return session.scalar(query)


def select_dishes(
    session,
    profile,
    conditions,
    order_by,
    limit=None,
    offset=None,
):
    query = (
        select(Dish, eta_minutes(profile))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*conditions)
        .order_by(order_by, Dish.id)
        .limit(limit)
        .offset(offset)
        .options(
            contains_eager(Dish.restaurant),
            selectinload(Dish.allergens),
        )
    )

    rows = session.execute(query).all()

    return rows


def to_restaurant(restaurant, profile):

    can_order = restaurant.is_open and restaurant.city == profile.city

    return RestaurantOut(
        id=restaurant.id,
        name=restaurant.name,
        city=restaurant.city,
        cuisine=restaurant.cuisine,
        rating=restaurant.rating,
        price_band=restaurant.price_band,
        opens_at=restaurant.opens_at,
        closes_at=restaurant.closes_at,
        is_open=restaurant.is_open,
        can_order=can_order,
    )


def to_dish(dish, eta):

    allergens = []

    for each_allergen in dish.allergens:
        allergens.append(each_allergen.code)

    return DishOut(
        id=dish.id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=allergens,
        price=dish.price,
        rating=dish.rating,
        prep_minutes=dish.prep_minutes,
        eta_minutes=eta,
    )


def log_search(event, filters, total, hidden):
    logger.info(
        event,
        extra={
            "fields": {
                "filters": sorted(filters.model_fields_set),
                "total": total,
                "hidden_dishes": hidden,
            }
        },
    )


def search_dishes(session, profile, filters):

    conditions = filter_conditions(
        session,
        profile,
        filters,
        Dish.rating,
    )

    # Add mandatory restrictions from the user profile.
    safe_conditions = conditions + safe_for(profile)

    if filters.sort == SortBy.PRICE:
        order_by = Dish.price.asc()

    elif filters.sort == SortBy.ETA:
        order_by = eta_minutes(profile).asc()

    else:
        order_by = Dish.rating.desc()

    rows = select_dishes(
        session,
        profile,
        safe_conditions,
        order_by,
        filters.limit,
        filters.offset,
    )

    items = []

    for each_dish, eta in rows:
        dish = to_dish(each_dish, eta)
        restaurant = to_restaurant(
            each_dish.restaurant,
            profile,
        )

        data = dish.model_dump()
        data["restaurant"] = restaurant

        items.append(DishMatch(**data))

    total = count_matches(
        session,
        Dish.id,
        safe_conditions,
    )

    requested_total = count_matches(
        session,
        Dish.id,
        conditions,
    )

    hidden = requested_total - total
    log_search("dishes_searched", filters, total, hidden)

    return DishPage(
        total=total,
        hidden_dishes=hidden,
        items=items,
    )


def search_restaurants(session, profile, filters):

    conditions = filter_conditions(
        session,
        profile,
        filters,
        Restaurant.rating,
    )

    safe_conditions = conditions + safe_for(profile)

    lowest_price = func.min(Dish.price)
    fastest_eta = func.min(eta_minutes(profile))

    if filters.sort == SortBy.PRICE:
        order_by = lowest_price.asc()

    elif filters.sort == SortBy.ETA:
        order_by = fastest_eta.asc()

    else:
        order_by = Restaurant.rating.desc()

    query = (
        select(
            Restaurant,
            func.count(Dish.id),
            lowest_price,
            fastest_eta,
        )
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(*safe_conditions)
        .group_by(Restaurant.id)
        .order_by(order_by, Restaurant.id)
        .limit(filters.limit)
        .offset(filters.offset)
    )

    rows = session.execute(query).all()

    items = []

    for restaurant, dish_count, price, eta in rows:
        restaurant_data = to_restaurant(
            restaurant,
            profile,
        )

        data = restaurant_data.model_dump()
        data["matching_dishes"] = dish_count
        data["lowest_price"] = price
        data["fastest_eta_minutes"] = eta

        items.append(RestaurantMatch(**data))

    total = count_matches(
        session,
        Restaurant.id,
        safe_conditions,
    )

    requested_dishes = count_matches(
        session,
        Dish.id,
        conditions,
    )

    safe_dishes = count_matches(
        session,
        Dish.id,
        safe_conditions,
    )

    hidden = requested_dishes - safe_dishes
    log_search("restaurants_searched", filters, total, hidden)

    return RestaurantPage(
        total=total,
        hidden_dishes=hidden,
        items=items,
    )


def find_restaurant(session, restaurant_id):

    restaurant = session.get(
        Restaurant,
        restaurant_id,
    )

    if restaurant is None:
        raise NotFound("Restaurant not found")

    return restaurant


def get_restaurant(session, profile, restaurant_id):

    restaurant = find_restaurant(
        session,
        restaurant_id,
    )

    return to_restaurant(restaurant, profile)


def get_menu(session, profile, restaurant_id):

    restaurant = get_restaurant(
        session,
        profile,
        restaurant_id,
    )

    conditions = [Dish.restaurant_id == restaurant_id]

    safe_conditions = conditions + safe_for(profile)

    rows = select_dishes(
        session,
        profile,
        safe_conditions,
        Dish.name.asc(),
    )

    items = []

    for each_dish, eta in rows:
        items.append(to_dish(each_dish, eta))

    total = count_matches(
        session,
        Dish.id,
        conditions,
    )

    return MenuOut(
        restaurant=restaurant,
        hidden_dishes=total - len(items),
        items=items,
    )
