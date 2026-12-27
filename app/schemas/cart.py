from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import MAX_CART_QUANTITY
from app.schemas.common import Text


class CartItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dish_id: Text
    quantity: Annotated[int, Field(ge=1, le=MAX_CART_QUANTITY)] = 1


class QuantityIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: Annotated[int, Field(ge=0, le=MAX_CART_QUANTITY)]


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dish_id: str
    name: str
    price: int
    quantity: int


class CartOut(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[ItemOut]
    total: int
    eta_minutes: int | None
    over_budget: bool
    problems: list[str]
