from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import CurrentUser, SessionDep
from app.schemas import (
    DishPage,
    MenuOut,
    RestaurantOut,
    RestaurantPage,
    SearchFilters,
    Text,
)
from app.services import catalogue

router = APIRouter(prefix="/api", tags=["catalogue"])

Filters = Annotated[SearchFilters, Query()]


@router.get("/dishes")
def search_dishes(
    filters: Filters,
    user: CurrentUser,
    session: SessionDep,
) -> DishPage:

    return catalogue.search_dishes(
        session,
        user.profile,
        filters,
    )


@router.get("/restaurants")
def search_restaurants(
    filters: Filters,
    user: CurrentUser,
    session: SessionDep,
) -> RestaurantPage:

    return catalogue.search_restaurants(
        session,
        user.profile,
        filters,
    )


@router.get("/restaurants/{restaurant_id}")
def get_restaurant(
    restaurant_id: Text,
    user: CurrentUser,
    session: SessionDep,
) -> RestaurantOut:

    return catalogue.get_restaurant(
        session,
        user.profile,
        restaurant_id,
    )


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: Text,
    user: CurrentUser,
    session: SessionDep,
) -> MenuOut:

    return catalogue.get_menu(
        session,
        user.profile,
        restaurant_id,
    )
