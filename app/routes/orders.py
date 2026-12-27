from uuid import UUID

from fastapi import APIRouter, status

from app.dependencies import CurrentUser, SessionDep
from app.schemas.orders import OrderOut, PlaceOrderIn, PreviewOut
from app.services import orders

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("/preview")
def preview_order(user: CurrentUser, session: SessionDep) -> PreviewOut:
    return orders.preview_order(session, user)


@router.post("", status_code=status.HTTP_201_CREATED)
def place_order(data: PlaceOrderIn, user: CurrentUser, session: SessionDep) -> OrderOut:
    return orders.place_order(session, user, data.confirmation_id, data.accept_total)


@router.get("")
def list_orders(user: CurrentUser, session: SessionDep) -> list[OrderOut]:
    return orders.list_orders(session, user)


@router.get("/{order_id}")
def track_order(order_id: UUID, user: CurrentUser, session: SessionDep) -> OrderOut:
    return orders.track_order(session, user, order_id)


@router.post("/{order_id}/cancel")
def cancel_order(order_id: UUID, user: CurrentUser, session: SessionDep) -> OrderOut:
    return orders.cancel_order(session, user, order_id)
