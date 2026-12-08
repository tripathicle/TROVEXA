from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Inventory, Order, Product

ORDERS = "/api/orders"
CART_ITEMS = "/api/cart/items"
PASSWORD = "Customer123!Pass"


@pytest.fixture
def seeded(db: Session) -> Session:
    seed_development_data(db)
    return db


def _product_id(db: Session, slug: str) -> int:
    return db.query(Product).filter_by(slug=slug).one().id


def _set_stock(db: Session, product_id: int, quantity: int) -> None:
    inventory = db.query(Inventory).filter_by(product_id=product_id).one()
    inventory.quantity = quantity
    db.commit()


def _stock(db: Session, product_id: int) -> int:
    value = db.scalar(select(Inventory.quantity).where(Inventory.product_id == product_id))
    assert value is not None
    return value


def _headers_for(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": PASSWORD, "full_name": "Order User"},
    )
    assert response.status_code == 201, response.text
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _add(client: TestClient, headers: dict[str, str], product_id: int, quantity: int) -> None:
    response = client.post(
        CART_ITEMS, headers=headers, json={"product_id": product_id, "quantity": quantity}
    )
    assert response.status_code in (200, 201), response.text


def test_checkout_decrements_stock_and_clears_cart(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "aurora-wireless-headphones")
    _add(client, customer_headers, product_id, 2)

    response = client.post(
        ORDERS,
        headers=customer_headers,
        json={"shipping_address": "123 Test Street, Testville", "total": "0.01"},
    )
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["status"] == "paid"
    assert Decimal(order["total"]) == Decimal("259.98")
    assert len(order["items"]) == 1
    assert order["items"][0]["product_name"] == "Aurora Wireless Headphones"
    assert order["items"][0]["quantity"] == 2

    seeded.expire_all()
    assert _stock(seeded, product_id) == 38
    assert client.get("/api/cart", headers=customer_headers).json()["items"] == []
    assert seeded.scalar(select(func.count()).select_from(Order)) == 1


def test_checkout_rejects_empty_cart(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    response = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "123 Test Street"}
    )
    assert response.status_code == 400


def test_checkout_rejects_insufficient_stock_and_rolls_back(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "lumen-27-monitor")
    _add(client, customer_headers, product_id, 2)
    _set_stock(seeded, product_id, 1)

    response = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "123 Test Street"}
    )
    assert response.status_code == 409

    seeded.expire_all()
    assert _stock(seeded, product_id) == 1
    assert seeded.scalar(select(func.count()).select_from(Order)) == 0
    assert len(client.get("/api/cart", headers=customer_headers).json()["items"]) == 1


def test_second_checkout_on_sold_out_item_fails(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "pulse-bluetooth-speaker")
    _set_stock(seeded, product_id, 1)
    other_headers = _headers_for(client, "second-buyer@trovexa.dev")

    _add(client, customer_headers, product_id, 1)
    _add(client, other_headers, product_id, 1)

    first = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "123 Test Street"}
    )
    assert first.status_code == 201

    second = client.post(
        ORDERS, headers=other_headers, json={"shipping_address": "456 Other Street"}
    )
    assert second.status_code == 409

    seeded.expire_all()
    assert _stock(seeded, product_id) == 0
    assert seeded.scalar(select(func.count()).select_from(Order)) == 1


def test_order_detail_is_scoped_to_owner(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded, "halo-desk-lamp")
    _add(client, customer_headers, product_id, 1)
    order = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "123 Test Street"}
    ).json()

    other_headers = _headers_for(client, "not-owner@trovexa.dev")
    assert client.get(f"{ORDERS}/{order['id']}", headers=other_headers).status_code == 404
    assert client.get(f"{ORDERS}/{order['id']}", headers=customer_headers).status_code == 200
    assert client.get(ORDERS, headers=other_headers).json() == []
    assert len(client.get(ORDERS, headers=customer_headers).json()) == 1


def test_orders_are_newest_first(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    first_product = _product_id(seeded, "ember-ceramic-mug-set")
    _add(client, customer_headers, first_product, 1)
    first = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "First Street"}
    ).json()

    second_product = _product_id(seeded, "flow-yoga-mat")
    _add(client, customer_headers, second_product, 1)
    second = client.post(
        ORDERS, headers=customer_headers, json={"shipping_address": "Second Street"}
    ).json()

    orders = client.get(ORDERS, headers=customer_headers).json()
    assert [order["id"] for order in orders] == [second["id"], first["id"]]


def test_orders_require_auth(client: TestClient) -> None:
    assert client.get(ORDERS).status_code == 401
    assert client.post(ORDERS, json={"shipping_address": "123 Test Street"}).status_code == 401
