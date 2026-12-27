from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_ADDRESS
from app.core.logs import log_event
from app.models.users import Profile, User
from app.schemas.users import ProfileIn, ProfilePatch
from app.services.catalogue import find_allergens, find_city


def create_user(
    session: Session,
    data: ProfileIn,
    email: str | None = None,
    password_hash: str | None = None,
    is_eval: bool = False,
) -> User:
    city, lat, lng = find_city(session, data.city)
    if data.lat is not None:
        lat, lng = data.lat, data.lng

    profile = Profile(
        address=data.address,
        city=city,
        lat=lat,
        lng=lng,
        diet=data.diet.value,
        allergens=find_allergens(session, data.allergens),
        default_budget=data.default_budget,
    )
    user = User(email=email, password_hash=password_hash, is_eval=is_eval, profile=profile)
    session.add(user)
    session.commit()
    return user


def update_profile(session: Session, profile: Profile, data: ProfilePatch) -> None:
    changed = data.model_fields_set

    if "city" in changed:
        city, lat, lng = find_city(session, data.city)
        if city != profile.city:
            profile.city = city
            profile.address = DEFAULT_ADDRESS
            profile.lat = lat
            profile.lng = lng

    if "lat" in changed:
        profile.lat = data.lat
        profile.lng = data.lng

    if "allergens" in changed:
        profile.allergens = find_allergens(session, data.allergens)

    if "address" in changed:
        profile.address = data.address

    if "diet" in changed:
        profile.diet = data.diet.value

    if "default_budget" in changed:
        profile.default_budget = data.default_budget

    if "likes" in changed:
        profile.likes = data.likes

    session.commit()
    log_event("profile_updated", user_id=profile.user_id, changed=sorted(changed))
