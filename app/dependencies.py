from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.models.users import User
from app.services import auth

SessionDep = Annotated[Session, Depends(get_session)]


def get_token(credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]):
    return credentials.credentials


TokenDep = Annotated[str, Depends(get_token)]


def find_user(request: Request, session: Session, token: str, allow_guest: bool) -> User:
    user = auth.authenticate(session, token, allow_guest)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    request.state.user_id = user.id
    return user


def get_current_user(request: Request, session: SessionDep, token: TokenDep) -> User:
    return find_user(request, session, token, allow_guest=False)


def get_cart_user(request: Request, session: SessionDep, token: TokenDep) -> User:
    return find_user(request, session, token, allow_guest=True)


CurrentUser = Annotated[User, Depends(get_current_user)]
CartUser = Annotated[User, Depends(get_cart_user)]
