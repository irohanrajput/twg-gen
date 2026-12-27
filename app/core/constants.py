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


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


STATUSES_BEFORE_PICKUP = [OrderStatus.PLACED, OrderStatus.ACCEPTED, OrderStatus.PREPARING]

JWT_ALGORITHM = "HS256"
JWT_SECRET_MIN_LENGTH = 32
GUEST_CLAIM = "guest"
GUEST_TOKEN_HOURS = 2
GUEST_REFUSED = "Only the owner of this cart can do that"

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
TEXT_MAX_LENGTH = 300
CHAT_MAX_LENGTH = 1000
MAX_BUDGET = 100_000

COORDINATE_DECIMALS = 5
MAX_LATITUDE = 90
MAX_LONGITUDE = 180
DEFAULT_ADDRESS = "City centre"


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
TOP_DISHES = 3
USUAL_DISHES = 3
USUAL_RESTAURANTS = 2

TIME_ZONE = "Asia/Kolkata"


class Meal(StrEnum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    SNACKS = "evening snacks"
    DINNER = "dinner"


FIRST_MEAL_HOURS = {Meal.BREAKFAST: 5, Meal.LUNCH: 11, Meal.SNACKS: 16, Meal.DINNER: 19}

EARTH_RADIUS_KM = 6371
DELIVERY_SPEED_KMH = 20
MINUTES_PER_HOUR = 60

MAX_CART_QUANTITY = 20
HIGH_TOTAL = 2000
CONFIRMATION_MINUTES = 10
SIMULATOR_CHECK_SECONDS = 1

APP_NAME = "Twiggy Genie"
MCP_NAME = "twiggyyyyyyyyy"
LOCAL_HOST = "localhost:*"
MS_PER_SECOND = 1000
SERVER_ERROR = "Something went wrong"
CHAT_ERROR = "Something went wrong. Please try again."


class MessageType(StrEnum):
    USER_INPUT = "user_input"
    MODEL_OUTPUT = "model_output"
    FUNCTION_CALL = "function_call"
    FUNCTION_RESULT = "function_result"


class GeminiEvent(StrEnum):
    STEP_START = "step.start"
    STEP_DELTA = "step.delta"
    STEP_STOP = "step.stop"
    COMPLETED = "interaction.completed"
    ERROR = "error"


class GeminiDelta(StrEnum):
    TEXT = "text"
    THOUGHT_SIGNATURE = "thought_signature"
    ARGUMENTS = "arguments_delta"


class ChatEvent(StrEnum):
    TEXT = "text"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CART = "cart"
    ERROR = "error"
    DONE = "done"


class ToolName(StrEnum):
    SEARCH_RESTAURANTS = "search_restaurants"
    GET_MENU = "get_menu"
    ADD_TO_CART = "add_to_cart"
    VIEW_CART = "view_cart"
    PREVIEW_ORDER = "preview_order"
    PLACE_ORDER = "place_order"
    USER_PROFILE = "user_profile"


GUEST_TOOLS = [
    ToolName.SEARCH_RESTAURANTS,
    ToolName.GET_MENU,
    ToolName.ADD_TO_CART,
    ToolName.VIEW_CART,
]


class AudioType(StrEnum):
    WEBM = "audio/webm"
    MP4 = "audio/mp4"
    OGG = "audio/ogg"


MAX_AUDIO_LENGTH = 2_000_000
YES_NEEDED = 1
YES_NEEDED_HIGH_TOTAL = 2
MAX_ROUNDS = 10
GAVE_UP = "I couldn't finish that. Could you say it another way?"
FULL_TURNS = 3
RECENT_TURNS = 10
MAX_TURNS = 100
