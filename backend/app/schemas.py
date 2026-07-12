from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: str = Field(min_length=1, max_length=40)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class CollectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: str | None = Field(default=None, min_length=1, max_length=40)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class CollectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    color: str


class CardCreate(BaseModel):
    collection_id: int
    player_name: str = Field(min_length=1, max_length=160)
    card_number: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default="Panini", max_length=120)
    series: str | None = Field(default="Prizm", max_length=120)
    season: str | None = Field(default=None, max_length=40)
    team: str | None = Field(default=None, max_length=160)
    rarity: str | None = Field(default=None, max_length=80)
    grading_company: str | None = Field(default=None, max_length=80)
    grade: str | None = Field(default=None, max_length=40)
    image_front_url: str | None = None
    image_back_url: str | None = None
    purchase_price_cents: int = Field(ge=0)
    current_value_cents: int | None = Field(default=None, ge=0)
    currency: str = Field(default="CNY", pattern=r"^[A-Z]{3}$")
    acquired_at: date = Field(default_factory=date.today)
    notes: str | None = Field(default=None, max_length=2000)
    tone: Literal["violet", "gold", "cyan", "ruby"] = "violet"


class CardUpdate(BaseModel):
    collection_id: int | None = None
    player_name: str | None = Field(default=None, min_length=1, max_length=160)
    card_number: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=120)
    series: str | None = Field(default=None, max_length=120)
    season: str | None = Field(default=None, max_length=40)
    team: str | None = Field(default=None, max_length=160)
    rarity: str | None = Field(default=None, max_length=80)
    grading_company: str | None = Field(default=None, max_length=80)
    grade: str | None = Field(default=None, max_length=40)
    image_front_url: str | None = None
    image_back_url: str | None = None
    purchase_price_cents: int | None = Field(default=None, ge=0)
    current_value_cents: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    acquired_at: date | None = None
    notes: str | None = Field(default=None, max_length=2000)
    tone: Literal["violet", "gold", "cyan", "ruby"] | None = None


class CardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    collection_id: int
    player_name: str
    card_number: str | None
    manufacturer: str | None
    series: str | None
    season: str | None
    team: str | None
    rarity: str | None
    grading_company: str | None
    grade: str | None
    image_front_url: str | None
    image_back_url: str | None
    purchase_price_cents: int
    current_value_cents: int
    currency: str
    acquired_at: date
    notes: str | None
    tone: str
    created_at: datetime
    updated_at: datetime


class CardPage(BaseModel):
    items: list[CardRead]
    next_cursor: int | None


class TransactionCreate(BaseModel):
    transaction_type: Literal["purchase", "sale", "adjustment"]
    amount_cents: int = Field(ge=0)
    occurred_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=1000)


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    card_id: int
    transaction_type: str
    amount_cents: int
    occurred_at: datetime
    notes: str | None


class PortfolioMetrics(BaseModel):
    total_value_cents: int
    total_cost_cents: int
    change_percent: float
    card_count: int
    graded_percent: float
    roi_percent: float
    health_score: int


class TrendPoint(BaseModel):
    date: date
    value_cents: int


class DashboardRead(BaseModel):
    portfolio: PortfolioMetrics
    trend: list[TrendPoint]
    recent_cards: list[CardRead]


class ErrorBody(BaseModel):
    code: str
    message: str
    details: object | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
