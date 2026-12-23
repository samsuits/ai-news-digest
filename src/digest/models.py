from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class RawItem(BaseModel):
    """One piece of news, in the same shape for every source."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source_type: Literal["youtube", "feed", "social"]
    source_name: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: HttpUrl
    published_at: datetime | None = None
    summary: str = ""

    @field_validator("published_at")
    @classmethod
    def to_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("published_at needs a time zone")
        return value.astimezone(timezone.utc)
