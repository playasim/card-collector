from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .models import Card, CardTransaction, Collection
from .schemas import (
    CardCreate,
    CardPage,
    CardRead,
    CardUpdate,
    CollectionCreate,
    CollectionRead,
    CollectionUpdate,
    DashboardRead,
    TransactionCreate,
    TransactionRead,
)
from .services import calculate_dashboard, upsert_today_snapshot


router = APIRouter(prefix="/api")
DbSession = Annotated[Session, Depends(get_db)]
CURRENT_USER_ID = 1


def get_owned_collection(db: Session, collection_id: int) -> Collection:
    collection = db.scalar(
        select(Collection).where(
            Collection.id == collection_id,
            Collection.user_id == CURRENT_USER_ID,
        )
    )
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    return collection


def get_owned_card(db: Session, card_id: int) -> Card:
    card = db.scalar(
        select(Card).where(
            Card.id == card_id,
            Card.user_id == CURRENT_USER_ID,
            Card.deleted_at.is_(None),
        )
    )
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/dashboard", response_model=DashboardRead)
def dashboard(
    db: DbSession,
    range_name: Annotated[Literal["7d", "30d", "1y"], Query(alias="range")] = "30d",
) -> DashboardRead:
    return calculate_dashboard(db, CURRENT_USER_ID, range_name)


@router.get("/collections", response_model=list[CollectionRead])
def list_collections(db: DbSession) -> list[Collection]:
    return list(
        db.scalars(
            select(Collection)
            .where(Collection.user_id == CURRENT_USER_ID)
            .order_by(Collection.id)
        ).all()
    )


@router.post("/collections", response_model=CollectionRead, status_code=status.HTTP_201_CREATED)
def create_collection(payload: CollectionCreate, db: DbSession) -> Collection:
    collection = Collection(user_id=CURRENT_USER_ID, **payload.model_dump())
    db.add(collection)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Collection name already exists") from exc
    db.refresh(collection)
    return collection


@router.patch("/collections/{collection_id}", response_model=CollectionRead)
def update_collection(
    collection_id: int, payload: CollectionUpdate, db: DbSession
) -> Collection:
    collection = get_owned_collection(db, collection_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(collection, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Collection name already exists") from exc
    db.refresh(collection)
    return collection


@router.delete("/collections/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_collection(collection_id: int, db: DbSession) -> Response:
    collection = get_owned_collection(db, collection_id)
    active_cards = db.scalar(
        select(func.count(Card.id)).where(
            Card.collection_id == collection.id,
            Card.deleted_at.is_(None),
        )
    )
    if active_cards:
        raise HTTPException(status_code=409, detail="Collection still contains cards")
    db.delete(collection)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/cards", response_model=CardPage)
def list_cards(
    db: DbSession,
    after_id: int | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    collection_id: int | None = None,
    category: str | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> CardPage:
    query = (
        select(Card)
        .join(Collection, Collection.id == Card.collection_id)
        .where(Card.user_id == CURRENT_USER_ID, Card.deleted_at.is_(None))
    )
    if after_id is not None:
        query = query.where(Card.id < after_id)
    if collection_id is not None:
        query = query.where(Card.collection_id == collection_id)
    if category:
        query = query.where(Collection.category == category)
    if search:
        term = f"%{search}%"
        query = query.where(
            or_(Card.player_name.ilike(term), Card.card_number.ilike(term), Card.team.ilike(term))
        )
    rows = list(db.scalars(query.order_by(Card.id.desc()).limit(limit + 1)).all())
    has_more = len(rows) > limit
    items = rows[:limit]
    return CardPage(items=items, next_cursor=items[-1].id if has_more and items else None)


@router.post("/cards", response_model=CardRead, status_code=status.HTTP_201_CREATED)
def create_card(payload: CardCreate, db: DbSession) -> Card:
    get_owned_collection(db, payload.collection_id)
    data = payload.model_dump()
    if data["current_value_cents"] is None:
        data["current_value_cents"] = data["purchase_price_cents"]
    card = Card(user_id=CURRENT_USER_ID, **data)
    db.add(card)
    db.flush()
    db.add(
        CardTransaction(
            card_id=card.id,
            transaction_type="purchase",
            amount_cents=card.purchase_price_cents,
            occurred_at=datetime.combine(
                card.acquired_at, datetime.min.time(), tzinfo=timezone.utc
            ),
        )
    )
    upsert_today_snapshot(db, CURRENT_USER_ID)
    db.commit()
    db.refresh(card)
    return card


@router.get("/cards/{card_id}", response_model=CardRead)
def read_card(card_id: int, db: DbSession) -> Card:
    return get_owned_card(db, card_id)


@router.patch("/cards/{card_id}", response_model=CardRead)
def update_card(card_id: int, payload: CardUpdate, db: DbSession) -> Card:
    card = get_owned_card(db, card_id)
    data = payload.model_dump(exclude_unset=True)
    if "collection_id" in data and data["collection_id"] is not None:
        get_owned_collection(db, data["collection_id"])
    for field, value in data.items():
        setattr(card, field, value)
    db.flush()
    upsert_today_snapshot(db, CURRENT_USER_ID)
    db.commit()
    db.refresh(card)
    return card


@router.delete("/cards/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_card(card_id: int, db: DbSession) -> Response:
    card = get_owned_card(db, card_id)
    card.deleted_at = datetime.now(timezone.utc)
    db.flush()
    upsert_today_snapshot(db, CURRENT_USER_ID)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/cards/{card_id}/transactions", response_model=list[TransactionRead])
def list_transactions(card_id: int, db: DbSession) -> list[CardTransaction]:
    get_owned_card(db, card_id)
    return list(
        db.scalars(
            select(CardTransaction)
            .where(CardTransaction.card_id == card_id)
            .order_by(CardTransaction.occurred_at.desc(), CardTransaction.id.desc())
        ).all()
    )


@router.post(
    "/cards/{card_id}/transactions",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(
    card_id: int, payload: TransactionCreate, db: DbSession
) -> CardTransaction:
    get_owned_card(db, card_id)
    transaction = CardTransaction(
        card_id=card_id,
        **payload.model_dump(exclude_none=True),
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction
