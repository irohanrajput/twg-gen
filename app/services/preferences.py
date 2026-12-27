from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.constants import ToolName
from app.core.errors import InvalidInput
from app.core.prompts import USER_PROFILE_DESCRIPTION
from app.models.users import Profile
from app.schemas.preferences import PreferencesIn, PreferencesOut
from app.schemas.users import ProfilePatch
from app.services.catalogue import find_allergens
from app.services.favourites import get_usual_dishes, get_usual_restaurants
from app.services.users import update_profile

USER_PROFILE_TOOL = {
    "type": "function",
    "name": ToolName.USER_PROFILE,
    "description": USER_PROFILE_DESCRIPTION,
    "parameters": PreferencesIn.model_json_schema(),
}


def save_preferences(session: Session, profile: Profile, changes: PreferencesIn) -> None:
    patch = {}
    if changes.add_allergens or changes.remove_allergens:
        added = find_allergens(session, changes.add_allergens)
        removed = find_allergens(session, changes.remove_allergens)
        allergens = set(profile.allergens) - set(removed) | set(added)
        patch["allergens"] = [allergen.code for allergen in allergens]
    if changes.likes is not None:
        patch["likes"] = changes.likes.strip() or None
    if patch:
        update_profile(session, profile, ProfilePatch(**patch))


def use_user_profile(
    session: Session, profile: Profile, arguments: dict
) -> tuple[dict | str, bool]:
    try:
        save_preferences(session, profile, PreferencesIn(**arguments))
    except (InvalidInput, ValidationError) as error:
        return str(error), True

    preferences = PreferencesOut(
        allergens=[allergen.code for allergen in profile.allergens],
        likes=profile.likes,
        usual_dishes=get_usual_dishes(session, profile),
        usual_restaurants=get_usual_restaurants(session, profile),
    )
    return preferences.model_dump(), False
