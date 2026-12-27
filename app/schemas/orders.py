from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.core.constants import OrderStatus
from app.schemas.cart import CartOut, ItemOut


class PreviewOut(BaseModel):
    confirmation_id: UUID
    expires_at: datetime
    address: str
    cart: CartOut
    must_accept_total: bool


class PlaceOrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirmation_id: UUID
    accept_total: bool = False


class OrderOut(BaseModel):
    id: UUID
    status: OrderStatus
    restaurant_name: str
    address: str
    items: list[ItemOut]
    total: int
    eta_minutes: int
    travel_minutes: int
    minutes_left: int
    created_at: datetime
