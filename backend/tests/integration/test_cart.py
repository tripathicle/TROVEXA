from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Inventory, Product

CART = "/api/cart"
ITEMS = "/api/cart/items"
PASSWORD = "Customer123!Pass"


@pytest.fixture
def seeded(db: Session) -> Session:
    seed_development_data(db)
    return db


def _product_id(db: Session, slug: str) -> int:
    return db.query(Product).filter_by(slug=slug).one().id


def _headers_for(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": PASSWORD, "full_name": "Cart User"},
    )
    assert response.status_code == 201, response.text
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_cart_add_get_update_delete(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    response = client.get(CART, headers=customer_headers)
    assert response.status_code == 200
    assert response.json()["items"] == []
    assert Decimal(response.json()["subtotal"]) == Decimal("0")

    product_id = _product_id(seeded, "aurora-wireless-headphones")
    response = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 2}
    )
    assert response.status_code == 201, response.text
    item = response.json()
    assert item["product_id"] == product_id
    assert item["quantity"] == 2
    assert Decimal(item["line_total"]) == Decimal("259.98")
    assert item["stock"] == 40

    body = client.get(CART, headers=customer_headers).json()
    assert len(body["items"]) == 1
    assert Decimal(body["subtotal"]) == Decimal("259.98")

    response = client.patch(
        f"{ITEMS}/{item['id']}", headers=customer_headers, json={"quantity": 3}
    )
    assert response.status_code == 200
    assert response.json()["quantity"] == 3
    assert Decimal(response.json()["line_total"]) == Decimal("389.97")

    assert client.delete(f"{ITEMS}/{item['id']}", headers=customer_headers).status_code == 204
    assert client.get(CART, headers=customer_headers).json()["items"] == []


def test_add_same_product_increments(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "pulse-bluetooth-speaker")
    first = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 2}
    )
    assert first.status_code == 201
    second = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 3}
    )
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["quantity"] == 5


def test_quantity_cannot_exceed_stock(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "lumen-27-monitor")
    response = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 41}
    )
    assert response.status_code == 409

    assert (
        client.post(
            ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 30}
        ).status_code
        == 201
    )
    response = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 20}
    )
    assert response.status_code == 409


def test_inactive_product_rejected(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product = seeded.query(Product).filter_by(slug="flow-yoga-mat").one()
    product.is_active = False
    seeded.commit()

    response = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product.id, "quantity": 1}
    )
    assert response.status_code == 409


def test_cross_user_items_are_hidden(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "ember-ceramic-mug-set")
    item = client.post(
        ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": 1}
    ).json()

    other_headers = _headers_for(client, "other-cart@trovexa.dev")
    assert client.patch(
        f"{ITEMS}/{item['id']}", headers=other_headers, json={"quantity": 2}
    ).status_code == 404
    assert client.delete(f"{ITEMS}/{item['id']}", headers=other_headers).status_code == 404
    assert client.get(CART, headers=other_headers).json()["items"] == []


def test_cart_requires_auth(client: TestClient) -> None:
    assert client.get(CART).status_code == 401
    assert client.post(ITEMS, json={"product_id": 1, "quantity": 1}).status_code == 401


def test_quantity_bounds_are_validated(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "grip-resistance-band-kit")
    for quantity in (0, 100):
        response = client.post(
            ITEMS, headers=customer_headers, json={"product_id": product_id, "quantity": quantity}
        )
        assert response.status_code == 422


def test_inventory_helper_sanity(seeded: Session) -> None:
    inventory = seeded.query(Inventory).first()
    assert inventory is not None and inventory.quantity == 40
