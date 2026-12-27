from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.constants import (
    DEFAULT_PAGE_SIZE,
    MAX_ETA_MINUTES,
    MAX_OFFSET,
    MAX_PAGE_SIZE,
    MAX_RATING,
    MAX_SPICE,
    Diet,
    SortBy,
    VegType,
)
from app.schemas.common import Budget, Text

Rating = Annotated[float, Field(ge=0, le=MAX_RATING)]
Spice = Annotated[int, Field(ge=0, le=MAX_SPICE)]
EtaLimit = Annotated[int, Field(gt=0, le=MAX_ETA_MINUTES)]
PageSize = Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)]
Offset = Annotated[int, Field(ge=0, le=MAX_OFFSET)]


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Text | None = None
    restaurant_name: Text | None = None
    cuisine: Text | None = None
    diet: Diet | None = None

    exclude_allergens: list[Text] = Field(default_factory=list)

    max_price: Budget | None = None

    min_rating: Rating | None = None

    min_spice: Spice | None = None

    max_spice: Spice | None = None

    max_eta_minutes: EtaLimit | None = None

    include_closed: bool = False
    sort: SortBy = SortBy.RATING

    limit: PageSize = DEFAULT_PAGE_SIZE

    offset: Offset = 0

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
    opens_at: str
    closes_at: str
    is_open: bool
    can_order: bool


class TopDish(BaseModel):
    id: str
    name: str
    price: int
    eta_minutes: int


class RestaurantMatch(RestaurantOut):
    matching_dishes: int
    lowest_price: int
    fastest_eta_minutes: int
    top_dishes: list[TopDish]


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
    hidden_dishes: int
    items: list[DishMatch]


class RestaurantPage(BaseModel):
    total: int
    hidden_dishes: int
    items: list[RestaurantMatch]


class MenuOut(BaseModel):
    restaurant: RestaurantOut
    hidden_dishes: int
    items: list[DishOut]
