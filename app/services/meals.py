from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.constants import FIRST_MEAL_HOURS, TIME_ZONE, Meal


def get_meal(hour: int) -> Meal:
    current_meal = Meal.DINNER
    for meal, first_hour in FIRST_MEAL_HOURS.items():
        if hour >= first_hour:
            current_meal = meal
    return current_meal


def describe_time() -> str:
    now = datetime.now(ZoneInfo(TIME_ZONE))
    return f"{now:%H:%M}, {get_meal(now.hour)}"
