from fastapi import APIRouter

from app.dependencies import CartUser, CurrentUser, SessionDep
from app.schemas.auth import TokenOut
from app.schemas.cart import CartItemIn, CartOut, QuantityIn
from app.schemas.common import Text
from app.services import auth, cart

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("")
def view_cart(user: CartUser, session: SessionDep) -> CartOut:
    return cart.view_cart(session, user)


@router.post("/items")
def add_to_cart(data: CartItemIn, user: CartUser, session: SessionDep) -> CartOut:
    return cart.add_to_cart(session, user, data.dish_id, data.quantity)


@router.patch("/items/{dish_id}")
def update_cart_item(
    dish_id: Text, data: QuantityIn, user: CartUser, session: SessionDep
) -> CartOut:
    return cart.update_cart_item(session, user, dish_id, data.quantity)


@router.delete("")
def clear_cart(user: CurrentUser, session: SessionDep) -> CartOut:
    return cart.clear_cart(session, user)


@router.post("/share")
def share_cart(user: CurrentUser) -> TokenOut:
    return TokenOut(token=auth.share_cart(user))
