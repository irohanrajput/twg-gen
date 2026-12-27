from enum import StrEnum


class Diet(StrEnum):
    VEG = "veg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"
    NONVEG = "nonveg"


class VegType(StrEnum):
    VEG = "veg"
    EGG = "egg"
    NONVEG = "nonveg"


JWT_ALGORITHM = "HS256"
JWT_SECRET_MIN_LENGTH = 32

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
TEXT_MAX_LENGTH = 300
MAX_BUDGET = 100_000

COORDINATE_DECIMALS = 5
EVAL_ADDRESS = "City centre"


class SortBy(StrEnum):
    RATING = "rating"
    PRICE = "price"
    ETA = "eta"


MAX_RATING = 5
MAX_SPICE = 5
MAX_ETA_MINUTES = 180

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50
MAX_OFFSET = 10000

EARTH_RADIUS_KM = 6371
DELIVERY_SPEED_KMH = 20
MINUTES_PER_HOUR = 60
