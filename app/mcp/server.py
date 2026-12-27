from typing import Annotated
from uuid import UUID

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field, ValidationError

from app.core.config import settings
from app.core.constants import (
    DEFAULT_PAGE_SIZE,
    LOCAL_HOST,
    MAX_CART_QUANTITY,
    MCP_NAME,
    Diet,
    SortBy,
)
from app.core.prompts import MCP_INSTRUCTIONS
from app.mcp.auth import UserTokenVerifier, user_session
from app.schemas.cart import CartOut
from app.schemas.catalogue import (
    EtaLimit,
    MenuOut,
    Offset,
    PageSize,
    Rating,
    RestaurantPage,
    SearchFilters,
    Spice,
)
from app.schemas.common import Budget, Text
from app.schemas.orders import OrderOut, PreviewOut
from app.services import cart, orders, restaurants, search

mcp = MCPServer(
    MCP_NAME,
    instructions=MCP_INSTRUCTIONS,
    token_verifier=UserTokenVerifier(),
    auth=AuthSettings(issuer_url=settings.public_url, resource_server_url=None),
    log_level=None,
)


@mcp.tool()
def search_restaurants(
    query: Text | None = None,
    restaurant_name: Text | None = None,
    cuisine: Text | None = None,
    diet: Diet | None = None,
    exclude_allergens: list[Text] | None = None,
    max_price: Budget | None = None,
    min_rating: Rating | None = None,
    min_spice: Spice | None = None,
    max_spice: Spice | None = None,
    max_eta_minutes: EtaLimit | None = None,
    include_closed: bool = False,
    sort: SortBy = SortBy.RATING,
    limit: PageSize = DEFAULT_PAGE_SIZE,
    offset: Offset = 0,
) -> RestaurantPage:
    """Find restaurants in the user's city that serve matching dishes.
    `query` matches dish names. Send only the filters the user asked for.
    Spice goes from 0 (not spicy) to 5 (very hot).
    Each restaurant comes with its best-rated matching dishes in `top_dishes`.
    Dishes that break the user's diet or allergies are already left out."""
    try:
        filters = SearchFilters(
            query=query,
            restaurant_name=restaurant_name,
            cuisine=cuisine,
            diet=diet,
            exclude_allergens=exclude_allergens or [],
            max_price=max_price,
            min_rating=min_rating,
            min_spice=min_spice,
            max_spice=max_spice,
            max_eta_minutes=max_eta_minutes,
            include_closed=include_closed,
            sort=sort,
            limit=limit,
            offset=offset,
        )
    except ValidationError as error:
        raise ToolError(str(error)) from error

    with user_session(allow_guest=True) as (session, user):
        return search.search_restaurants(session, user.profile, filters)


@mcp.tool()
def get_menu(restaurant_id: Text) -> MenuOut:
    """Show the dishes at one restaurant that are safe for the user."""
    with user_session(allow_guest=True) as (session, user):
        return restaurants.get_menu(session, user.profile, restaurant_id)


@mcp.tool()
def add_to_cart(
    dish_id: Text,
    quantity: Annotated[int, Field(ge=0, le=MAX_CART_QUANTITY)] = 1,
) -> CartOut:
    """Add a dish to the cart or change its quantity. The quantity is the total the cart
    should hold: to add one more when it has 1, send 2. Quantity 0 removes the dish.
    A cart can hold dishes from several restaurants."""
    with user_session(allow_guest=True) as (session, user):
        return cart.set_cart_item(session, user, dish_id, quantity)


@mcp.tool()
def view_cart() -> CartOut:
    """Show the user's cart: dishes, total, ETA and any problems."""
    with user_session(allow_guest=True) as (session, user):
        return cart.view_cart(session, user)


@mcp.tool()
def preview_order() -> PreviewOut:
    """Check the cart and get a confirmation_id. Nothing is ordered yet.
    Show the user the dishes, total and address, then wait for a yes."""
    with user_session() as (session, user):
        return orders.preview_order(session, user)


@mcp.tool()
def place_order(confirmation_id: UUID, accept_total: bool = False) -> OrderOut:
    """Place the previewed order. Call only after the user says yes to the preview.
    If must_accept_total was true, ask the user about the total separately,
    and send accept_total=true only if they agree."""
    with user_session() as (session, user):
        return orders.place_order(session, user, confirmation_id, accept_total)


@mcp.tool()
def track_order(order_id: UUID) -> OrderOut:
    """Show the status of one of the user's orders and the minutes left until it arrives."""
    with user_session() as (session, user):
        return orders.track_order(session, user, order_id)


@mcp.tool()
def cancel_order(order_id: UUID) -> OrderOut:
    """Cancel an order. Works only before the restaurant starts preparing it."""
    with user_session() as (session, user):
        return orders.cancel_order(session, user, order_id)


mcp_app = mcp.streamable_http_app(
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=[settings.site_host, LOCAL_HOST],
        allowed_origins=[settings.public_url, f"http://{LOCAL_HOST}"],
    ),
)
