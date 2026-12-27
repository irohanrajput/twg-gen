from typing import Annotated
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.constants import (
    MAX_BUDGET,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    TEXT_MAX_LENGTH,
    Diet,
)

Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=TEXT_MAX_LENGTH,
        pattern=r"^[^\x00]+$",
    ),
]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]
Budget = Annotated[int, Field(gt=0, le=MAX_BUDGET)]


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


class SignupIn(ProfileIn):
    email: Email
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)


class LoginIn(BaseModel):
    email: Email
    password: str = Field(max_length=PASSWORD_MAX_LENGTH)


class EvalTokenIn(BaseModel):
    diet: Diet
    allergens: list[Text] = []
    city: Text
    budget: Budget | None = None


class TokenOut(BaseModel):
    token: str


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address: str
    city: str
    lat: float
    lng: float
    diet: Diet
    allergens: list[str]
    default_budget: int | None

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
