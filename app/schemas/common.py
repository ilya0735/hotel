from typing import Annotated
from pydantic import Field, StringConstraints


City = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )
]

GuestCount = Annotated[int, Field(ge=1, le=100)]

PositiveId = Annotated[int, Field(gt=0, le=2_147_483_647)]