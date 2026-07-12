"""Initial Card Vault schema.

Revision ID: 20260712_0001
Revises:
Create Date: 2026-07-12
"""

from alembic import op
import sqlalchemy as sa


revision = "20260712_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("avatar_url", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "collections",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("color", sa.String(length=7), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("length(name) > 0", name="collections_name_not_empty"),
        sa.UniqueConstraint("user_id", "name", name="collections_user_name_key"),
    )
    op.create_index("collections_user_id_idx", "collections", ["user_id"])
    op.create_table(
        "cards",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("collection_id", sa.BigInteger(), sa.ForeignKey("collections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("player_name", sa.Text(), nullable=False),
        sa.Column("card_number", sa.Text()),
        sa.Column("manufacturer", sa.Text()),
        sa.Column("series", sa.Text()),
        sa.Column("season", sa.Text()),
        sa.Column("team", sa.Text()),
        sa.Column("rarity", sa.Text()),
        sa.Column("grading_company", sa.Text()),
        sa.Column("grade", sa.Text()),
        sa.Column("image_front_url", sa.Text()),
        sa.Column("image_back_url", sa.Text()),
        sa.Column("purchase_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("current_value_cents", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("acquired_at", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("tone", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("purchase_price_cents >= 0", name="cards_purchase_price_nonnegative"),
        sa.CheckConstraint("current_value_cents >= 0", name="cards_current_value_nonnegative"),
        sa.CheckConstraint("length(player_name) > 0", name="cards_player_name_not_empty"),
    )
    op.create_index("cards_user_id_idx", "cards", ["user_id"])
    op.create_index("cards_collection_id_idx", "cards", ["collection_id"])
    op.create_index("cards_user_created_id_idx", "cards", ["user_id", "created_at", "id"])
    op.create_index(
        "cards_active_user_created_idx",
        "cards",
        ["user_id", "created_at"],
        postgresql_where=sa.text("deleted_at is null"),
    )
    op.create_table(
        "card_transactions",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("card_id", sa.BigInteger(), sa.ForeignKey("cards.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transaction_type", sa.Text(), nullable=False),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.CheckConstraint("amount_cents >= 0", name="card_transactions_amount_nonnegative"),
        sa.CheckConstraint(
            "transaction_type in ('purchase', 'sale', 'adjustment')",
            name="card_transactions_type_valid",
        ),
    )
    op.create_index("card_transactions_card_id_idx", "card_transactions", ["card_id"])
    op.create_index(
        "card_transactions_card_occurred_idx",
        "card_transactions",
        ["card_id", "occurred_at"],
    )
    op.create_table(
        "portfolio_snapshots",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("total_value_cents", sa.BigInteger(), nullable=False),
        sa.Column("card_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("total_value_cents >= 0", name="portfolio_snapshots_value_nonnegative"),
        sa.CheckConstraint("card_count >= 0", name="portfolio_snapshots_count_nonnegative"),
        sa.UniqueConstraint("user_id", "snapshot_date", name="portfolio_snapshots_user_date_key"),
    )
    op.create_index("portfolio_snapshots_user_id_idx", "portfolio_snapshots", ["user_id"])
    op.create_index(
        "portfolio_snapshots_user_date_idx",
        "portfolio_snapshots",
        ["user_id", "snapshot_date"],
    )


def downgrade() -> None:
    op.drop_table("portfolio_snapshots")
    op.drop_table("card_transactions")
    op.drop_table("cards")
    op.drop_table("collections")
    op.drop_table("users")
