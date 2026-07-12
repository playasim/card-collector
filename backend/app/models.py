from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


id_type = BigInteger().with_variant(Integer, "sqlite")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(id_type, Identity(), primary_key=True)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    collections: Mapped[list[Collection]] = relationship(back_populates="user")
    cards: Mapped[list[Card]] = relationship(back_populates="user")


class Collection(Base):
    __tablename__ = "collections"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="collections_user_name_key"),
        CheckConstraint("length(name) > 0", name="collections_name_not_empty"),
        Index("collections_user_id_idx", "user_id"),
    )

    id: Mapped[int] = mapped_column(id_type, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#d6b35f")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="collections")
    cards: Mapped[list[Card]] = relationship(back_populates="collection")


class Card(Base):
    __tablename__ = "cards"
    __table_args__ = (
        CheckConstraint("purchase_price_cents >= 0", name="cards_purchase_price_nonnegative"),
        CheckConstraint("current_value_cents >= 0", name="cards_current_value_nonnegative"),
        CheckConstraint("length(player_name) > 0", name="cards_player_name_not_empty"),
        Index("cards_user_id_idx", "user_id"),
        Index("cards_collection_id_idx", "collection_id"),
        Index("cards_user_created_id_idx", "user_id", "created_at", "id"),
        Index(
            "cards_active_user_created_idx",
            "user_id",
            "created_at",
            postgresql_where=text("deleted_at is null"),
        ),
    )

    id: Mapped[int] = mapped_column(id_type, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="RESTRICT"), nullable=False
    )
    player_name: Mapped[str] = mapped_column(Text, nullable=False)
    card_number: Mapped[str | None] = mapped_column(Text)
    manufacturer: Mapped[str | None] = mapped_column(Text)
    series: Mapped[str | None] = mapped_column(Text)
    season: Mapped[str | None] = mapped_column(Text)
    team: Mapped[str | None] = mapped_column(Text)
    rarity: Mapped[str | None] = mapped_column(Text)
    grading_company: Mapped[str | None] = mapped_column(Text)
    grade: Mapped[str | None] = mapped_column(Text)
    image_front_url: Mapped[str | None] = mapped_column(Text)
    image_back_url: Mapped[str | None] = mapped_column(Text)
    purchase_price_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    current_value_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="CNY")
    acquired_at: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    notes: Mapped[str | None] = mapped_column(Text)
    tone: Mapped[str] = mapped_column(Text, nullable=False, default="violet")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="cards")
    collection: Mapped[Collection] = relationship(back_populates="cards")
    transactions: Mapped[list[CardTransaction]] = relationship(
        back_populates="card", cascade="all, delete-orphan"
    )


class CardTransaction(Base):
    __tablename__ = "card_transactions"
    __table_args__ = (
        CheckConstraint("amount_cents >= 0", name="card_transactions_amount_nonnegative"),
        CheckConstraint(
            "transaction_type in ('purchase', 'sale', 'adjustment')",
            name="card_transactions_type_valid",
        ),
        Index("card_transactions_card_id_idx", "card_id"),
        Index("card_transactions_card_occurred_idx", "card_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(id_type, Identity(), primary_key=True)
    card_id: Mapped[int] = mapped_column(
        ForeignKey("cards.id", ondelete="CASCADE"), nullable=False
    )
    transaction_type: Mapped[str] = mapped_column(Text, nullable=False)
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text)

    card: Mapped[Card] = relationship(back_populates="transactions")


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"
    __table_args__ = (
        UniqueConstraint("user_id", "snapshot_date", name="portfolio_snapshots_user_date_key"),
        CheckConstraint("total_value_cents >= 0", name="portfolio_snapshots_value_nonnegative"),
        CheckConstraint("card_count >= 0", name="portfolio_snapshots_count_nonnegative"),
        Index("portfolio_snapshots_user_id_idx", "user_id"),
        Index("portfolio_snapshots_user_date_idx", "user_id", "snapshot_date"),
    )

    id: Mapped[int] = mapped_column(id_type, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_value_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    card_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
