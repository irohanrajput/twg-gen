from math import cos, radians

from sqlalchemy import ColumnElement, Integer, case, cast, func

from app.core.constants import DELIVERY_SPEED_KMH, EARTH_RADIUS_KM, MINUTES_PER_HOUR
from app.models.catalogue import Dish, Restaurant
from app.models.users import Profile


def distance_km(profile: Profile) -> ColumnElement[float]:
    user_lat = radians(profile.lat)
    user_lng = radians(profile.lng)
    restaurant_lat = func.radians(Restaurant.lat)
    restaurant_lng = func.radians(Restaurant.lng)

    lat_part = func.power(func.sin((restaurant_lat - user_lat) / 2), 2)
    lng_part = func.power(func.sin((restaurant_lng - user_lng) / 2), 2)
    haversine = lat_part + cos(user_lat) * func.cos(restaurant_lat) * lng_part
    haversine = func.least(1.0, func.greatest(0.0, haversine))

    return 2 * EARTH_RADIUS_KM * func.asin(func.sqrt(haversine))


def travel_minutes(profile: Profile) -> ColumnElement[int]:
    travel_time = distance_km(profile) / DELIVERY_SPEED_KMH * MINUTES_PER_HOUR
    return cast(func.ceil(travel_time), Integer)


def eta_minutes(profile: Profile) -> ColumnElement[int | None]:
    eta = Dish.prep_minutes + travel_minutes(profile)
    return case((Restaurant.city == profile.city, eta), else_=None)
