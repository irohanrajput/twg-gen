from uuid import UUID

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, contains_eager

from app.core.constants import USUAL_DISHES, USUAL_RESTAURANTS
from app.models.catalogue import Dish, Restaurant
from app.models.users import DishCount, Profile
from app.schemas.preferences import UsualDish
from app.services.delivery import eta_minutes
from app.services.food_safety import profile_safety_conditions


def count_order(session: Session, user_id: UUID, dish_ids: list[str]) -> None:
    rows = [{"user_id": user_id, "dish_id": dish_id, "order_count": 1} for dish_id in dish_ids]
    session.execute(
        insert(DishCount)
        .values(rows)
        .on_conflict_do_update(
            index_elements=[DishCount.user_id, DishCount.dish_id],
            set_={"order_count": DishCount.order_count + 1},
        )
    )


def uncount_order(session: Session, user_id: UUID, dish_ids: list[str]) -> None:
    session.execute(
        update(DishCount)
        .where(DishCount.user_id == user_id, DishCount.dish_id.in_(dish_ids))
        .values(order_count=DishCount.order_count - 1)
    )


def has_ordered(session: Session, user_id: UUID) -> bool:
    query = select(DishCount.dish_id).where(DishCount.user_id == user_id, DishCount.order_count > 0)
    return session.scalar(query.limit(1)) is not None


def usual_conditions(profile: Profile) -> list[ColumnElement[bool]]:
    return [
        DishCount.user_id == profile.user_id,
        DishCount.order_count > 0,
        Restaurant.city == profile.city,
        Restaurant.is_open.is_(True),
        *profile_safety_conditions(profile),
    ]


def get_usual_dishes(session: Session, profile: Profile) -> list[UsualDish]:
    query = (
        select(Dish, eta_minutes(profile))
        .select_from(DishCount)
        .join(DishCount.dish)
        .join(Dish.restaurant)
        .where(*usual_conditions(profile))
        .order_by(DishCount.order_count.desc(), Dish.id)
        .limit(USUAL_DISHES)
        .options(contains_eager(Dish.restaurant))
    )
    dishes = []
    for dish, eta in session.execute(query):
        dishes.append(
            UsualDish(
                id=dish.id,
                name=dish.name,
                restaurant=dish.restaurant.name,
                price=dish.price,
                eta_minutes=eta,
            )
        )
    return dishes


def get_usual_restaurants(session: Session, profile: Profile) -> list[str]:
    query = (
        select(Restaurant.name)
        .select_from(DishCount)
        .join(DishCount.dish)
        .join(Dish.restaurant)
        .where(*usual_conditions(profile))
        .group_by(Restaurant.id)
        .order_by(func.sum(DishCount.order_count).desc(), Restaurant.id)
        .limit(USUAL_RESTAURANTS)
    )
    return session.scalars(query).all()
