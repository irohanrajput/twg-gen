from fastapi import APIRouter

from app.dependencies import CurrentUser, SessionDep
from app.schemas.users import ProfilePatch, UserOut
from app.services.users import update_profile

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(data: ProfilePatch, user: CurrentUser, session: SessionDep):
    update_profile(session, user.profile, data)
    return user
