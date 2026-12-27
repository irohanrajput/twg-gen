from pydantic import BaseModel, Field

from app.core.constants import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, Diet
from app.schemas.common import Budget, Email, Text
from app.schemas.users import ProfileIn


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
