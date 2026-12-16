from pydantic import BaseModel, ConfigDict, Field, model_validator


class RoomCategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    capacity: int = Field(ge=1, le=100, strict=True)


class RoomCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hotel_id: int
    name: str
    capacity: int


class RoomCategoryUpdate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str | None = Field(default=None, min_length=1, max_length=100)
    capacity: int | None = Field(default=None, ge=1, le=100, strict=True)

    @model_validator(mode="after")
    def validate_update(self):
        data = self.model_dump(exclude_unset=True)

        if not data:
            raise ValueError("Укажите хотя бы одно поле")

        if None in data.values():
            raise ValueError("Поля не могут быть null")

        return self