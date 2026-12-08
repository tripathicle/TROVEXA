from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class CreateReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str | None = Field(default=None, max_length=120)
    body: str = Field(max_length=5000)

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("body")
    @classmethod
    def _clean_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Review body cannot be empty")
        return value


class ReviewResponse(BaseModel):
    id: int
    product_id: int
    rating: int
    title: str | None
    body: str
    created_at: datetime
    reviewer: str


class ReviewListResponse(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    page_size: int
