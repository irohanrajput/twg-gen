from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.constants import TEXT_MAX_LENGTH
from app.schemas.common import Text


class PreferencesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    add_allergens: Annotated[
        list[Text], Field(description="Allergies the user said they have")
    ] = []
    remove_allergens: Annotated[
        list[Text], Field(description="Allergies the user asked to remove")
    ] = []
    likes: Annotated[
        str,
        StringConstraints(max_length=TEXT_MAX_LENGTH, pattern=r"^[^\x00]*$"),
        Field(
            description="Everything the user said they like to eat, in a few words. "
            "It replaces the saved likes, so keep the ones that still hold. Empty clears it."
        ),
    ] = None


class UsualDish(BaseModel):
    id: str
    name: str
    restaurant: str
    price: int
    eta_minutes: int


class PreferencesOut(BaseModel):
    allergens: list[str]
    likes: str | None
    usual_dishes: list[UsualDish]
    usual_restaurants: list[str]
