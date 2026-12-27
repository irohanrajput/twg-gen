import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.config import settings
from app.core.constants import SIMULATOR_CHECK_SECONDS, OrderStatus
from app.core.db import SessionLocal
from app.core.logs import log_error, log_event
from app.models.orders import Order

NEXT_STATUS = {
    OrderStatus.PLACED: OrderStatus.ACCEPTED,
    OrderStatus.ACCEPTED: OrderStatus.PREPARING,
    OrderStatus.PREPARING: OrderStatus.OUT_FOR_DELIVERY,
    OrderStatus.OUT_FOR_DELIVERY: OrderStatus.DELIVERED,
}


def advance_orders() -> None:
    now = datetime.now(UTC)
    # skip_locked lets several copies of the app run without moving an order twice.
    query = select(Order).where(Order.next_status_at <= now).with_for_update(skip_locked=True)
    with SessionLocal.begin() as session:
        for order in session.scalars(query):
            order.status = NEXT_STATUS[order.status]
            if order.status == OrderStatus.DELIVERED:
                order.next_status_at = None
            else:
                order.next_status_at = now + timedelta(seconds=settings.order_step_seconds)
            log_event("order_status_changed", order_id=order.id, status=order.status)


async def run_simulator() -> None:
    while True:
        try:
            await asyncio.to_thread(advance_orders)
        except Exception:
            log_error("simulator_failed")
        await asyncio.sleep(SIMULATOR_CHECK_SECONDS)
