from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

Lang = Literal["en", "hi", "kn"]


class TextNoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    customer_id: int | None = None


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=20)


class CustomerPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=20)


class OrderPatch(BaseModel):
    customer_id: int | None = None
    state: Literal["draft", "confirmed", "delivered", "cancelled"] | None = None
    advance_paid: bool | None = None
    keep_audio: bool | None = None


class CommandIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    lang: Lang = "hi"


class ApplyIn(BaseModel):
    changes: dict[str, dict[str, Any]] = Field(default_factory=dict)
    mark_paid: bool = False


class ConfirmIn(BaseModel):
    reply: str = Field(default="", max_length=2000)
    lang: Lang = "hi"


class PaymentIn(BaseModel):
    amount: float = Field(gt=0, le=10_000_000)
    method: str | None = Field(default=None, max_length=30)


class PaymentConfirmIn(BaseModel):
    amount: float | None = Field(default=None, gt=0, le=10_000_000)


class MergeIn(BaseModel):
    target_id: int
    lang: Lang = "hi"


class AskIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    lang: Lang = "hi"


class SettingsIn(BaseModel):
    business_name: str | None = Field(default=None, max_length=80)
    upi_vpa: str | None = Field(default=None, max_length=100)
    language: Lang | None = None
    owner_phone: str | None = Field(default=None, max_length=20)


class LoginIn(BaseModel):
    token: str = Field(min_length=1, max_length=200)
