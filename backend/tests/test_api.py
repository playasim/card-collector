from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_seeded_dashboard_matches_prototype(client: TestClient) -> None:
    response = client.get("/api/dashboard", params={"range": "30d"})
    assert response.status_code == 200
    body = response.json()
    assert body["portfolio"]["total_value_cents"] == 12_864_000
    assert body["portfolio"]["card_count"] == 284
    assert body["portfolio"]["graded_percent"] == 76.1
    assert body["portfolio"]["roi_percent"] == 24.0
    assert body["portfolio"]["health_score"] == 82
    assert body["portfolio"]["change_percent"] == 12.6
    assert len(body["recent_cards"]) == 4
    assert body["recent_cards"][0]["player_name"] == "维克托·文班亚马"


def test_card_cursor_pagination_and_search(client: TestClient) -> None:
    first = client.get("/api/cards", params={"limit": 2}).json()
    assert len(first["items"]) == 2
    assert first["next_cursor"] is not None
    second = client.get(
        "/api/cards", params={"limit": 2, "after_id": first["next_cursor"]}
    ).json()
    assert len(second["items"]) == 2
    assert {item["id"] for item in first["items"]}.isdisjoint(
        {item["id"] for item in second["items"]}
    )

    search = client.get("/api/cards", params={"search": "库里"})
    assert search.status_code == 200
    assert search.json()["items"][0]["player_name"] == "斯蒂芬·库里"


def test_create_update_transaction_and_soft_delete(client: TestClient) -> None:
    collection_id = client.get("/api/collections").json()[0]["id"]
    create_response = client.post(
        "/api/cards",
        json={
            "collection_id": collection_id,
            "player_name": "科比·布莱恩特",
            "card_number": "#24",
            "team": "LOS ANGELES LAKERS",
            "rarity": "ICON",
            "purchase_price_cents": 880_000,
            "current_value_cents": 920_000,
            "tone": "gold",
        },
    )
    assert create_response.status_code == 201
    card = create_response.json()
    card_id = card["id"]

    update_response = client.patch(
        f"/api/cards/{card_id}", json={"current_value_cents": 950_000}
    )
    assert update_response.status_code == 200
    assert update_response.json()["current_value_cents"] == 950_000

    transactions = client.get(f"/api/cards/{card_id}/transactions").json()
    assert transactions[0]["transaction_type"] == "purchase"
    adjustment = client.post(
        f"/api/cards/{card_id}/transactions",
        json={"transaction_type": "adjustment", "amount_cents": 30_000},
    )
    assert adjustment.status_code == 201

    delete_response = client.delete(f"/api/cards/{card_id}")
    assert delete_response.status_code == 204
    assert client.get(f"/api/cards/{card_id}").status_code == 404


def test_collection_cannot_be_deleted_while_it_contains_cards(client: TestClient) -> None:
    collection_id = client.get("/api/collections").json()[0]["id"]
    response = client.delete(f"/api/collections/{collection_id}")
    assert response.status_code == 409


def test_validation_error_shape(client: TestClient) -> None:
    collection_id = client.get("/api/collections").json()[0]["id"]
    response = client.post(
        "/api/cards",
        json={
            "collection_id": collection_id,
            "player_name": "",
            "purchase_price_cents": -1,
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
