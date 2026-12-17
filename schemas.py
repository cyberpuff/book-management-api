from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Text255 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Year = Annotated[int, Field(ge=0, le=2100)]
Genre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class BookCreate(BaseModel):
    # The example is what the /docs page shows in the request box
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"title": "Dune", "author": "Frank Herbert", "published_year": 1965}]
        }
    )

    title: Text255
    author: Text255
    published_year: Year | None = None
    genre: Genre | None = None


class BookUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"title": "New title"}]})

    title: Text255 | None = None
    author: Text255 | None = None
    published_year: Year | None = None
    genre: Genre | None = None

    @field_validator("title", "author")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    published_year: int | None = None
    genre: str | None = None
    

