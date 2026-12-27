from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field, StringConstraints

from app.core.constants import MAX_BUDGET, TEXT_MAX_LENGTH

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
