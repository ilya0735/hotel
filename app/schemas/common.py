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

GuestCount = Annotated[int, Field(ge=1)]