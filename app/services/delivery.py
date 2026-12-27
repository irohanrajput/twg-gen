from math import cos, radians

from sqlalchemy import Integer, case, cast, func

from app.core.constants import DELIVERY_SPEED_KMH, EARTH_RADIUS_KM, MINUTES_PER_HOUR
from app.models.catalogue import Dish, Restaurant


def distance_km(profile):
    user_lat = radians(profile.lat)
    user_lng = radians(profile.lng)
    restaurant_lat = func.radians(Restaurant.lat)
    restaurant_lng = func.radians(Restaurant.lng)

    lat_part = func.power(func.sin((restaurant_lat - user_lat) / 2), 2)
    lng_part = func.power(func.sin((restaurant_lng - user_lng) / 2), 2)
    haversine = lat_part + cos(user_lat) * func.cos(restaurant_lat) * lng_part

    return 2 * EARTH_RADIUS_KM * func.asin(func.sqrt(haversine))


def eta_minutes(profile):
    travel_time = distance_km(profile) / DELIVERY_SPEED_KMH * MINUTES_PER_HOUR
    eta = cast(func.ceil(Dish.prep_minutes + travel_time), Integer)
    return case((Restaurant.city == profile.city, eta), else_=None)
