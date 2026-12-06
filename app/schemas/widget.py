import uuid
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WidgetField(BaseModel):
    key: str = Field(min_length=1, max_length=40, pattern=r"^[a-zA-Z][a-zA-Z0-9_]{0,39}$")
    label: str = Field(min_length=1, max_length=80)
    type: Literal["text", "email", "tel", "textarea"] = "text"
    required: bool = True


class WidgetCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    widget_type: Literal["signup", "contact", "cta", "popover"] = "signup"
    button_text: str = Field(default="Submit", min_length=1, max_length=80)
    fields: list[WidgetField] = Field(default_factory=list, max_length=20)
    allowed_origins: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("allowed_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        normalized: list[str] = []
        for origin in origins:
            value = origin.strip().rstrip("/")
            parsed = urlsplit(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
                raise ValueError("Each allowed origin must be an origin such as https://example.com")
            if value not in normalized:
                normalized.append(value)
        return normalized

    @field_validator("fields")
    @classmethod
    def unique_field_keys(cls, fields: list[WidgetField]) -> list[WidgetField]:
        keys = [item.key.lower() for item in fields]
        if len(keys) != len(set(keys)):
            raise ValueError("Widget field keys must be unique")
        return fields


class WidgetUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    widget_type: Literal["signup", "contact", "cta", "popover"] | None = None
    button_text: str | None = Field(default=None, min_length=1, max_length=80)
    fields: list[WidgetField] | None = Field(default=None, max_length=20)
    allowed_origins: list[str] | None = Field(default=None, max_length=20)
    is_active: bool | None = None

    @field_validator("allowed_origins")
    @classmethod
    def validate_origins(cls, origins: list[str] | None) -> list[str] | None:
        if origins is None:
            return origins
        normalized: list[str] = []
        for origin in origins:
            value = origin.strip().rstrip("/")
            parsed = urlsplit(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
                raise ValueError("Each allowed origin must be an origin such as https://example.com")
            if value not in normalized:
                normalized.append(value)
        return normalized

    @field_validator("fields")
    @classmethod
    def unique_field_keys(cls, fields: list[WidgetField] | None) -> list[WidgetField] | None:
        if fields is None:
            return fields
        keys = [item.key.lower() for item in fields]
        if len(keys) != len(set(keys)):
            raise ValueError("Widget field keys must be unique")
        return fields


class WidgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    public_id: str
    title: str
    description: str | None
    widget_type: str
    button_text: str
    fields: list[WidgetField]
    allowed_origins: list[str]
    is_active: bool
    version: int
    embed_snippet: str
    created_at: datetime
    updated_at: datetime