from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import CartUser, SessionDep
from app.schemas.catalogue import (
    DishPage,
    MenuOut,
    RestaurantOut,
    RestaurantPage,
    SearchFilters,
)
from app.schemas.common import Text
from app.services import restaurants, search

router = APIRouter(prefix="/api", tags=["catalogue"])

Filters = Annotated[SearchFilters, Query()]


@router.get("/dishes")
def search_dishes(filters: Filters, user: CartUser, session: SessionDep) -> DishPage:
    return search.search_dishes(session, user.profile, filters)


@router.get("/restaurants")
def search_restaurants(filters: Filters, user: CartUser, session: SessionDep) -> RestaurantPage:
    return search.search_restaurants(session, user.profile, filters)


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(restaurant_id: Text, user: CartUser, session: SessionDep) -> RestaurantOut:
    return restaurants.get_restaurant(session, user.profile, restaurant_id)


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: Text, user: CartUser, session: SessionDep) -> MenuOut:
    return restaurants.get_menu(session, user.profile, restaurant_id)
