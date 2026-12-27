import logging

from app.models.customers import Profile, User
from app.services.catalogue import find_allergens, find_city

logger = logging.getLogger(__name__)


def create_user(session, data, email=None, password_hash=None, is_eval=False):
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


def update_profile(session, profile, data):
    changes = data.model_dump(mode="json", exclude_unset=True)

    if "allergens" in changes:
        changes["allergens"] = find_allergens(session, data.allergens)

    if "city" in changes:
        city, lat, lng = find_city(session, data.city)
        changes["city"] = city
        if city != profile.city and "lat" not in changes:
            changes["lat"], changes["lng"] = lat, lng

    for field, value in changes.items():
        setattr(profile, field, value)
    session.commit()
    logger.info(
        "profile_updated",
        extra={"fields": {"user_id": profile.user_id, "changed": sorted(changes)}},
    )
