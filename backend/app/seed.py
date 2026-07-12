from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Card, CardTransaction, Collection, PortfolioSnapshot, User


COLLECTIONS = [
    ("篮球卡", "basketball", "#d6b35f"),
    ("足球卡", "football", "#4ea998"),
    ("棒球卡", "baseball", "#4b94c6"),
    ("宝可梦与 TCG", "tcg", "#c95f68"),
    ("签字与纪念卡", "memorabilia", "#9b64b5"),
]

CARDS = [
    {
        "player_name": "维克托·文班亚马",
        "card_number": "#136",
        "team": "SAN ANTONIO SPURS",
        "rarity": "RC",
        "purchase_price_cents": 10_540_00,
        "current_value_cents": 12_480_00,
        "tone": "violet",
    },
    {
        "player_name": "斯蒂芬·库里",
        "card_number": "#30",
        "team": "GOLDEN STATE WARRIORS",
        "rarity": "GRADED",
        "grading_company": "PSA",
        "grade": "10",
        "purchase_price_cents": 36_346_00,
        "current_value_cents": 38_600_00,
        "tone": "gold",
    },
    {
        "player_name": "卢卡·东契奇",
        "card_number": "#177",
        "team": "DALLAS MAVERICKS",
        "rarity": "RC",
        "purchase_price_cents": 8_793_00,
        "current_value_cents": 9_840_00,
        "tone": "cyan",
    },
    {
        "player_name": "勒布朗·詹姆斯",
        "card_number": "#221",
        "team": "LOS ANGELES LAKERS",
        "rarity": "ICON",
        "grading_company": "BGS",
        "grade": "9.5",
        "purchase_price_cents": 16_293_00,
        "current_value_cents": 16_750_00,
        "tone": "ruby",
    },
]


def seed_database(db: Session) -> None:
    if db.scalar(select(User.id).limit(1)) is not None:
        return

    user = User(email="collector@card-vault.local", display_name="季言川")
    db.add(user)
    db.flush()

    collections: list[Collection] = []
    for name, category, color in COLLECTIONS:
        collection = Collection(
            user_id=user.id,
            name=name,
            category=category,
            color=color,
        )
        db.add(collection)
        collections.append(collection)
    db.flush()

    now = datetime.now(timezone.utc)
    for index, card_data in enumerate(CARDS):
        card = Card(
            user_id=user.id,
            collection_id=collections[0].id,
            manufacturer="Panini",
            series="Prizm",
            season="2024",
            acquired_at=date.today() - timedelta(days=index * 3),
            created_at=now - timedelta(hours=index),
            updated_at=now - timedelta(hours=index),
            **card_data,
        )
        db.add(card)
        db.flush()
        db.add(
            CardTransaction(
                card_id=card.id,
                transaction_type="purchase",
                amount_cents=card.purchase_price_cents,
                occurred_at=now - timedelta(days=index * 3),
            )
        )

    filler_value_total = 50_970_00
    filler_cost_total = 31_770_00
    filler_count = 280
    value_base, value_remainder = divmod(filler_value_total, filler_count)
    cost_base, cost_remainder = divmod(filler_cost_total, filler_count)
    tones = ["violet", "gold", "cyan", "ruby"]
    for index in range(filler_count):
        card = Card(
            user_id=user.id,
            collection_id=collections[index % len(collections)].id,
            player_name=f"档案藏卡 {index + 1:03d}",
            card_number=f"#{500 + index}",
            manufacturer="Card Vault",
            series="Archive",
            season="2024",
            team="PRIVATE COLLECTION",
            rarity="GRADED" if index < 214 else "BASE",
            grading_company="PSA" if index < 214 else None,
            grade="9" if index < 214 else None,
            purchase_price_cents=cost_base + (1 if index < cost_remainder else 0),
            current_value_cents=value_base + (1 if index < value_remainder else 0),
            tone=tones[index % len(tones)],
            acquired_at=date.today() - timedelta(days=30 + index),
            created_at=now - timedelta(days=30 + index),
            updated_at=now - timedelta(days=30 + index),
        )
        db.add(card)
        db.flush()
        db.add(
            CardTransaction(
                card_id=card.id,
                transaction_type="purchase",
                amount_cents=card.purchase_price_cents,
                occurred_at=now - timedelta(days=30 + index),
            )
        )

    total_cents = sum(item["current_value_cents"] for item in CARDS) + filler_value_total
    values = [0.874, 0.882, 0.888, 0.914, 0.921, 0.936, 0.943, 0.952, 0.958, 0.960, 0.982, 1.0]
    for index, multiplier in enumerate(values):
        snapshot_date = date.today() - timedelta(days=(len(values) - index - 1) * 3)
        db.add(
            PortfolioSnapshot(
                user_id=user.id,
                snapshot_date=snapshot_date,
                total_value_cents=round(total_cents * multiplier),
                card_count=len(CARDS),
            )
        )
    db.commit()


if __name__ == "__main__":
    from .database import SessionLocal

    with SessionLocal() as session:
        seed_database(session)
