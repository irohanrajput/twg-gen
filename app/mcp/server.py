from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings

from app.core.config import settings
from app.mcp.auth import UserTokenVerifier, user_session
from app.schemas.cart import CartOut
from app.services import cart

mcp = MCPServer(
    "twiggyyyyyyyyy",
    token_verifier=UserTokenVerifier(),
    auth=AuthSettings(issuer_url=settings.public_url, resource_server_url=None),
    log_level="INFO"
)


@mcp.tool()
def view_cart()->CartOut:
        """show the user's cart: dishes, total, ETA and any problems"""
        with user_session() as (session, user):
            return cart.view_cart(session, user)
        
        
mcp_app = mcp.streamable_http_app(stateless_http=True, json_response=True)