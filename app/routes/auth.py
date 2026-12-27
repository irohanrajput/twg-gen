from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import SessionDep, TokenDep, get_current_user
from app.schemas.auth import LoginIn, SignupIn, TokenOut
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(data: SignupIn, session: SessionDep) -> TokenOut:
    return TokenOut(token=auth.signup(session, data))


@router.post("/login")
def login(data: LoginIn, session: SessionDep) -> TokenOut:
    token = auth.login(session, data.email, data.password)
    if token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    return TokenOut(token=token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_user)],
)
def logout(session: SessionDep, token: TokenDep):
    auth.logout(session, token)
