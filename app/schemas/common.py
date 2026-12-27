from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field, StringConstraints

from app.core.constants import (
    CHAT_MAX_LENGTH,
    MAX_BUDGET,
    MAX_LATITUDE,
    MAX_LONGITUDE,
    TEXT_MAX_LENGTH,
)


def limited_text(max_length: int) -> StringConstraints:
    return StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=max_length,
        pattern=r"^[^\x00]+$",
    )


Text = Annotated[str, limited_text(TEXT_MAX_LENGTH)]
ChatText = Annotated[str, limited_text(CHAT_MAX_LENGTH)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Latitude = Annotated[float, Field(ge=-MAX_LATITUDE, le=MAX_LATITUDE, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-MAX_LONGITUDE, le=MAX_LONGITUDE, allow_inf_nan=False)]
Budget = Annotated[int, Field(gt=0, le=MAX_BUDGET)]
