from contextlib import contextmanager

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError

from app.core.db import SessionLocal
from app.core.errors import InvalidInput, NotAllowed, NotFound
from app.services.auth import authenticate
from app.services.tokens import read_token


class UserTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        claims = read_token(token)
        if claims is None:
            return None

        return AccessToken(token=token, client_id=str(claims.user_id), scopes=[])


# Every tool runs inside this: it opens a database session, finds the user from
# the token, turns refusals into errors the assistant can read, then closes the session.
@contextmanager
def user_session(allow_guest: bool = False):
    token = get_access_token().token
    with SessionLocal() as session:
        try:
            user = authenticate(session, token, allow_guest)
            if user is None:
                raise ToolError("Your token has expired. Please log in again.")
            yield session, user
        except (InvalidInput, NotAllowed, NotFound) as error:
            raise ToolError(str(error)) from error
