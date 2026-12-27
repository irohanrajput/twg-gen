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
