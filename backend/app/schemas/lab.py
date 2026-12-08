from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator

WAF_CATEGORIES = ("sqli", "xss", "protocol", "body", "custom", "rate")


class LabFixture(BaseModel):
    name: str
    description: str


class SecurityInfoResponse(BaseModel):
    fixtures: list[LabFixture]


class SqliResponse(BaseModel):
    matches: list[str]
    parameterized: bool
    input: str
    note: str


class XssReflectResponse(BaseModel):
    input: str
    encoded: str


class XssNoteRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class LabNoteResponse(BaseModel):
    id: int
    content: str
    created_at: datetime


class LabNoteListResponse(BaseModel):
    items: list[LabNoteResponse]


class CsrfTokenResponse(BaseModel):
    csrf_token: str


class IdorItemResponse(BaseModel):
    id: int
    name: str
    secret_note: str


class IdorItemListResponse(BaseModel):
    items: list[IdorItemResponse]


class BolaOrderResponse(BaseModel):
    id: int
    status: str
    total: str
    created_at: datetime


class JwtInspectRequest(BaseModel):
    token: str = Field(min_length=1, max_length=4096)


class JwtInspectResponse(BaseModel):
    valid: bool
    claims: dict[str, Any] | None = None


class UploadResponse(BaseModel):
    filename: str
    content_type: str | None
    size: int
    validated: bool


class FileResponse(BaseModel):
    name: str
    content: str
    truncated: bool


class CorsInfoResponse(BaseModel):
    allowed_origins: list[str]
    request_origin: str | None


class ValidateDemoRequest(BaseModel):
    email: EmailStr
    quantity: int = Field(ge=1, le=10)
    username: str = Field(pattern=r"^[a-z0-9_]{3,20}$")
    url: HttpUrl


class ValidateDemoResponse(BaseModel):
    email: str
    quantity: int
    username: str
    url: str


class WafPayloadRequest(BaseModel):
    category: str
    value: str = Field(max_length=512)

    @field_validator("category")
    @classmethod
    def _allowed_category(cls, value: str) -> str:
        if value not in WAF_CATEGORIES:
            raise ValueError("Unsupported category")
        return value
