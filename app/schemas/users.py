from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.core.constants import Diet
from app.schemas.common import Budget, Latitude, Longitude, Text


class LocationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lat: Latitude = None
    lng: Longitude = None

    @model_validator(mode="after")
    def coordinates_come_together(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be sent together")
        return self


class ProfileIn(LocationIn):
    address: Text
    city: Text
    diet: Diet
    allergens: list[Text]
    default_budget: Budget | None = None


class ProfilePatch(LocationIn):
    address: Text = None
    city: Text = None
    diet: Diet = None
    allergens: list[Text] = None
    default_budget: Budget | None = None
    likes: Text | None = None


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address: str
    city: str
    lat: float
    lng: float
    diet: Diet
    allergens: list[str]
    default_budget: int | None
    likes: str | None

    @field_validator("allergens", mode="before")
    @classmethod
    def to_codes(cls, allergens):
        return [allergen.code for allergen in allergens]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None
    is_eval: bool
    profile: ProfileOut
