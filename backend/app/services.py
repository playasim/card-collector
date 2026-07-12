from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Card, PortfolioSnapshot
from .schemas import DashboardRead, PortfolioMetrics, TrendPoint


RANGE_DAYS = {"7d": 7, "30d": 30, "1y": 365}


def calculate_dashboard(db: Session, user_id: int, range_name: str) -> DashboardRead:
    aggregates = db.execute(
        select(
            func.coalesce(func.sum(Card.current_value_cents), 0),
            func.coalesce(func.sum(Card.purchase_price_cents), 0),
            func.count(Card.id),
            func.count(Card.id).filter(Card.grading_company.is_not(None)),
        ).where(Card.user_id == user_id, Card.deleted_at.is_(None))
    ).one()
    total_value = int(aggregates[0])
    total_cost = int(aggregates[1])
    card_count = int(aggregates[2])
    graded_count = int(aggregates[3])
    roi_percent = round(((total_value - total_cost) / total_cost * 100), 1) if total_cost else 0.0
    graded_percent = round((graded_count / card_count * 100), 1) if card_count else 0.0

    start_date = date.today() - timedelta(days=RANGE_DAYS[range_name] - 1)
    snapshot_rows = db.scalars(
        select(PortfolioSnapshot)
        .where(
            PortfolioSnapshot.user_id == user_id,
            PortfolioSnapshot.snapshot_date >= start_date,
        )
        .order_by(PortfolioSnapshot.snapshot_date)
    ).all()
    trend = [
        TrendPoint(date=row.snapshot_date, value_cents=row.total_value_cents)
        for row in snapshot_rows
    ]
    if not trend or trend[-1].date != date.today():
        trend.append(TrendPoint(date=date.today(), value_cents=total_value))

    first_value = trend[0].value_cents if trend else total_value
    change_percent = (
        round((total_value - first_value) / first_value * 100, 1) if first_value else 0.0
    )
    health_score = round(min(100, max(0, 51 + graded_percent * 0.25 + max(roi_percent, 0) * 0.5)))

    recent_cards = db.scalars(
        select(Card)
        .where(Card.user_id == user_id, Card.deleted_at.is_(None))
        .order_by(Card.created_at.desc(), Card.id.desc())
        .limit(4)
    ).all()

    return DashboardRead(
        portfolio=PortfolioMetrics(
            total_value_cents=total_value,
            total_cost_cents=total_cost,
            change_percent=change_percent,
            card_count=card_count,
            graded_percent=graded_percent,
            roi_percent=roi_percent,
            health_score=health_score,
        ),
        trend=trend,
        recent_cards=list(recent_cards),
    )


def upsert_today_snapshot(db: Session, user_id: int) -> None:
    total_value, card_count = db.execute(
        select(
            func.coalesce(func.sum(Card.current_value_cents), 0),
            func.count(Card.id),
        ).where(Card.user_id == user_id, Card.deleted_at.is_(None))
    ).one()
    snapshot = db.scalar(
        select(PortfolioSnapshot).where(
            PortfolioSnapshot.user_id == user_id,
            PortfolioSnapshot.snapshot_date == date.today(),
        )
    )
    if snapshot is None:
        snapshot = PortfolioSnapshot(
            user_id=user_id,
            snapshot_date=date.today(),
            total_value_cents=int(total_value),
            card_count=int(card_count),
        )
        db.add(snapshot)
    else:
        snapshot.total_value_cents = int(total_value)
        snapshot.card_count = int(card_count)
