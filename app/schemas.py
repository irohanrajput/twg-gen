from typing import Annotated
from datetime import time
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

from app.core.constants import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    MAX_OFFSET,
    MAX_RATING,
    MAX_SPICE,
    MAX_ETA_MINUTES,
    SortBy,
    VegType,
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

class SortBy(StrEnum):
    RATING = "rating"
    PRICE = "price"
    ETA = "eta"


MAX_RATING = 5
MAX_SPICE = 5
MAX_ETA_MINUTES = 45

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50
MAX_OFFSET = 10000

EARTH_RADIUS_KM = 6371
DELIVERY_SPEED_KMH = 20
MINUTES_PER_HOUR = 60



class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Text | None = None
    restaurant_name: Text | None = None
    cuisine: Text | None = None
    diet: Diet | None = None

    exclude_allergens: list[Text] = Field(default_factory=list)

    max_price: Budget | None = None

    min_rating: float | None = Field(
        default=None, ge=0, le=MAX_RATING)

    min_spice: int | None = Field(
        default=None, ge=0, le=MAX_SPICE)

    max_spice: int | None = Field(
        default=None, ge=0, le=MAX_SPICE)

    max_eta_minutes: int | None = Field(
        default=None, gt=0, le=MAX_ETA_MINUTES)

    include_closed: bool = False
    sort: SortBy = SortBy.RATING

    limit: int = Field(
        default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)

    offset: int = Field(
        default=0, ge=0, le=MAX_OFFSET )

    @model_validator(mode="after")
    def validate_spice_range(self):
        if self.min_spice is not None and self.max_spice is not None:
            if self.min_spice > self.max_spice:
                raise ValueError("Invalid spice range")

        return self
    
    
    
class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    opens_at: time
    closes_at: time
    is_open: bool
    can_order: bool


class RestaurantMatch(RestaurantOut):
    matching_dishes: int
    lowest_price: int
    fastest_eta_minutes: int


class DishOut(BaseModel):
    id: str
    name: str
    veg_type: VegType
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    rating: float
    prep_minutes: int
    eta_minutes: int | None


class DishMatch(DishOut):
    restaurant: RestaurantOut


class DishPage(BaseModel):
    total: int
    hidden_by_profile: int
    items: list[DishMatch]


class RestaurantPage(BaseModel):
    total: int
    hidden_by_profile: int
    items: list[RestaurantMatch]


class MenuOut(BaseModel):
    restaurant: RestaurantOut
    hidden_by_profile: int
    items: list[DishOut]