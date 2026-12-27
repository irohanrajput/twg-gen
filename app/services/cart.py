from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.constants import MAX_CART_QUANTITY
from app.core.errors import NotAllowed, NotFound
from app.models.cart import CartItem
from app.models.catalogue import Dish
from app.models.orders import OrderItem
from app.models.users import Profile, User
from app.schemas.cart import CartOut, ItemOut
from app.services.delivery import eta_minutes
from app.services.food_safety import profile_safety_conditions


def lock_cart(session: Session, user: User) -> None:
    # Two requests from one user must not change or order the same cart at once.
    session.execute(select(User.id).where(User.id == user.id).with_for_update())


def get_items(session: Session, user: User) -> list[CartItem]:
    query = (
        select(CartItem)
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.dish_id)
        .options(joinedload(CartItem.dish).joinedload(Dish.restaurant))
    )
    return session.scalars(query).all()


def find_problems(session: Session, profile: Profile, dishes: list[Dish]) -> list[str]:
    dish_ids = [dish.id for dish in dishes]
    query = select(Dish.id).where(Dish.id.in_(dish_ids), *profile_safety_conditions(profile))
    safe_ids = session.scalars(query).all()

    problems = []
    for dish in dishes:
        problem = None
        if dish.restaurant.city != profile.city:
            problem = f"{dish.restaurant.name} doesn't deliver in {profile.city}"
        elif not dish.restaurant.is_open:
            problem = f"{dish.restaurant.name} is closed"
        elif dish.id not in safe_ids:
            problem = f"{dish.name} doesn't fit your diet or allergies"

        if problem is not None and problem not in problems:
            problems.append(problem)
    return problems


def get_eta(session: Session, profile: Profile, dishes: list[Dish]) -> int | None:
    dish_ids = [dish.id for dish in dishes]
    query = (
        select(func.max(eta_minutes(profile)))
        .select_from(Dish)
        .join(Dish.restaurant)
        .where(Dish.id.in_(dish_ids))
    )
    return session.scalar(query)


def list_restaurants(items: list[ItemOut] | list[OrderItem]) -> str:
    names = dict.fromkeys(item.restaurant_name for item in items)
    return ", ".join(names)


def view_cart(session: Session, user: User) -> CartOut:
    profile = user.profile
    cart_items = get_items(session, user)
    dishes = [item.dish for item in cart_items]

    items = []
    total = 0
    for item in cart_items:
        dish = item.dish
        items.append(
            ItemOut(
                dish_id=dish.id,
                name=dish.name,
                restaurant_name=dish.restaurant.name,
                price=dish.price,
                quantity=item.quantity,
            )
        )
        total += dish.price * item.quantity

    return CartOut(
        restaurant_name=list_restaurants(items) or None,
        items=items,
        total=total,
        eta_minutes=get_eta(session, profile, dishes),
        over_budget=profile.default_budget is not None and total > profile.default_budget,
        problems=find_problems(session, profile, dishes),
    )


def save_quantity(session: Session, user: User, dish: Dish, quantity: int) -> None:
    problems = find_problems(session, user.profile, [dish])
    if problems:
        raise NotAllowed(problems[0])

    current_item = None
    total_quantity = quantity
    for item in get_items(session, user):
        if item.dish_id == dish.id:
            current_item = item
        else:
            total_quantity += item.quantity

    if total_quantity > MAX_CART_QUANTITY:
        raise NotAllowed(f"A cart can hold up to {MAX_CART_QUANTITY} items")

    if current_item is None:
        session.add(CartItem(user_id=user.id, dish_id=dish.id, quantity=quantity))
    else:
        current_item.quantity = quantity


def get_dish(session: Session, dish_id: str) -> Dish:
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise NotFound("Dish not found")
    return dish


def add_to_cart(session: Session, user: User, dish_id: str, quantity: int) -> CartOut:
    lock_cart(session, user)
    dish = get_dish(session, dish_id)
    item = session.get(CartItem, (user.id, dish_id))
    if item is not None:
        quantity += item.quantity

    save_quantity(session, user, dish, quantity)
    session.commit()
    return view_cart(session, user)


def update_cart_item(session: Session, user: User, dish_id: str, quantity: int) -> CartOut:
    lock_cart(session, user)
    item = session.get(CartItem, (user.id, dish_id))
    if item is None:
        raise NotFound("This dish is not in your cart")

    if quantity == 0:
        session.delete(item)
    else:
        save_quantity(session, user, item.dish, quantity)
    session.commit()
    return view_cart(session, user)


def set_cart_item(session: Session, user: User, dish_id: str, quantity: int) -> CartOut:
    if quantity == 0:
        return update_cart_item(session, user, dish_id, quantity)

    lock_cart(session, user)
    save_quantity(session, user, get_dish(session, dish_id), quantity)
    session.commit()
    return view_cart(session, user)


def clear_cart(session: Session, user: User) -> CartOut:
    lock_cart(session, user)
    session.execute(delete(CartItem).where(CartItem.user_id == user.id))
    session.commit()
    return view_cart(session, user)
