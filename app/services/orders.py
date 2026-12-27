from datetime import UTC, datetime, timedelta
from math import ceil
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.constants import (
    CONFIRMATION_MINUTES,
    HIGH_TOTAL,
    MAX_PAGE_SIZE,
    STATUSES_BEFORE_PICKUP,
    OrderStatus,
)
from app.core.errors import NotAllowed, NotFound
from app.core.logs import log_event
from app.models.cart import CartItem
from app.models.catalogue import Dish
from app.models.orders import Confirmation, Order, OrderItem
from app.models.users import User
from app.schemas.cart import CartOut
from app.schemas.orders import OrderOut, PreviewOut
from app.services.cart import list_restaurants, lock_cart, view_cart
from app.services.delivery import travel_minutes
from app.services.favourites import count_order, uncount_order

CANCELLABLE = [OrderStatus.PLACED, OrderStatus.ACCEPTED]


def get_orderable_cart(session: Session, user: User) -> CartOut:
    cart = view_cart(session, user)
    if not cart.items:
        raise NotAllowed("Your cart is empty")
    if cart.problems:
        raise NotAllowed(". ".join(cart.problems))
    return cart


def make_snapshot(cart: CartOut, address: str) -> dict:
    items = [item.model_dump() for item in cart.items]
    return {"items": items, "total": cart.total, "address": address}


def must_accept_total(cart: CartOut) -> bool:
    return cart.total > HIGH_TOTAL or cart.over_budget


def preview_order(session: Session, user: User) -> PreviewOut:
    cart = get_orderable_cart(session, user)
    address = user.profile.address
    confirmation = Confirmation(
        user_id=user.id,
        snapshot=make_snapshot(cart, address),
        expires_at=datetime.now(UTC) + timedelta(minutes=CONFIRMATION_MINUTES),
    )
    session.add(confirmation)
    session.commit()
    return PreviewOut(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        address=address,
        cart=cart,
        must_accept_total=must_accept_total(cart),
    )


def check_confirmation(session: Session, user: User, confirmation_id: UUID) -> Confirmation:
    confirmation = session.get(Confirmation, confirmation_id)
    if confirmation is None or confirmation.user_id != user.id:
        raise NotFound("Confirmation not found. Preview the order first.")
    if session.scalar(select(Order.id).where(Order.confirmation_id == confirmation_id)):
        raise NotAllowed("This confirmation was already used")
    if confirmation.expires_at <= datetime.now(UTC):
        raise NotAllowed("This confirmation has expired. Preview the order again.")
    return confirmation


def place_order(
    session: Session, user: User, confirmation_id: UUID, accept_total: bool
) -> OrderOut:
    lock_cart(session, user)
    confirmation = check_confirmation(session, user, confirmation_id)
    cart = get_orderable_cart(session, user)
    address = user.profile.address

    if make_snapshot(cart, address) != confirmation.snapshot:
        raise NotAllowed("Your order has changed since the preview. Preview it again.")
    if must_accept_total(cart) and not accept_total:
        raise NotAllowed(f"The total is ₹{cart.total}. Ask the user to accept it first.")

    dish_ids = [item.dish_id for item in cart.items]
    travel = session.scalar(
        select(func.max(travel_minutes(user.profile)))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(Dish.id.in_(dish_ids))
    )
    order = Order(
        user_id=user.id,
        confirmation_id=confirmation_id,
        status=OrderStatus.PLACED,
        address=address,
        total=cart.total,
        eta_minutes=cart.eta_minutes,
        travel_minutes=travel,
        next_status_at=datetime.now(UTC) + timedelta(seconds=settings.order_step_seconds),
        items=[OrderItem(**item.model_dump()) for item in cart.items],
    )
    session.add(order)
    count_order(session, user.id, dish_ids)
    session.execute(delete(CartItem).where(CartItem.user_id == user.id))
    session.commit()
    log_event("order_placed", user_id=user.id, order_id=order.id, total=order.total)
    return to_order(order)


def get_minutes_left(order: Order) -> int:
    if order.next_status_at is None:
        return 0

    seconds_left = (order.next_status_at - datetime.now(UTC)).total_seconds()
    step_left = max(0, seconds_left) / settings.order_step_seconds
    if order.status == OrderStatus.OUT_FOR_DELIVERY:
        return ceil(order.travel_minutes * step_left)

    step_count = len(STATUSES_BEFORE_PICKUP)
    steps_after_this = step_count - STATUSES_BEFORE_PICKUP.index(order.status) - 1
    prep_minutes = order.eta_minutes - order.travel_minutes
    prep_left = prep_minutes * (steps_after_this + step_left) / step_count
    return ceil(prep_left + order.travel_minutes)


def to_order(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        status=order.status,
        restaurant_name=list_restaurants(order.items),
        address=order.address,
        items=order.items,
        total=order.total,
        eta_minutes=order.eta_minutes,
        travel_minutes=order.travel_minutes,
        minutes_left=get_minutes_left(order),
        created_at=order.created_at,
    )


def list_orders(session: Session, user: User) -> list[OrderOut]:
    query = (
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .limit(MAX_PAGE_SIZE)
        .options(selectinload(Order.items))
    )
    return [to_order(order) for order in session.scalars(query)]


def track_order(session: Session, user: User, order_id: UUID) -> OrderOut:
    order = session.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if order is None:
        raise NotFound("Order not found")
    return to_order(order)


def cancel_order(session: Session, user: User, order_id: UUID) -> OrderOut:
    query = select(Order).where(Order.id == order_id, Order.user_id == user.id)
    order = session.scalar(query.with_for_update())
    if order is None:
        raise NotFound("Order not found")
    if order.status not in CANCELLABLE:
        raise NotAllowed(f"This order is {order.status} and can't be cancelled")

    order.status = OrderStatus.CANCELLED
    order.next_status_at = None
    uncount_order(session, user.id, [item.dish_id for item in order.items])
    session.commit()
    log_event("order_cancelled", user_id=user.id, order_id=order.id)
    return to_order(order)
