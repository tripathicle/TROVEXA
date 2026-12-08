from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Category, Inventory, Order, OrderItem, Product, User

PRODUCTS = "/api/products"
CATEGORIES = "/api/categories"
ADMIN = "/api/admin"
TRANSITIONS = {
    "pending": {"paid", "processing", "cancelled"},
    "paid": {"processing", "shipped", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


@pytest.fixture
def seeded(db: Session) -> Session:
    seed_development_data(db)
    return db


def _user(db: Session, email: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    assert user is not None
    return user


def _order(
    db: Session,
    email: str,
    status: str,
    total: str,
    product_id: int | None = None,
) -> Order:
    order = Order(
        user_id=_user(db, email).id,
        status=status,
        total=Decimal(total),
        shipping_address="123 Test Street",
    )
    db.add(order)
    db.flush()
    if product_id is not None:
        product = db.get(Product, product_id)
        assert product is not None
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product_id,
                product_name=product.name,
                unit_price=product.price,
                quantity=1,
            )
        )
    db.commit()
    db.refresh(order)
    return order


def _product_id(seeded: Session, slug: str) -> int:
    return seeded.scalar(select(Product.id).where(Product.slug == slug))  # type: ignore[return-value]


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("get", f"{ADMIN}/dashboard", None),
        ("get", f"{ADMIN}/orders", None),
        ("patch", f"{ADMIN}/orders/1", {"status": "paid"}),
        ("patch", f"{ADMIN}/products/1/inventory", {"quantity": 1}),
        ("post", PRODUCTS, None),
        ("put", f"{PRODUCTS}/1", None),
        ("delete", f"{PRODUCTS}/1", None),
        ("post", CATEGORIES, None),
        ("put", f"{CATEGORIES}/1", None),
        ("delete", f"{CATEGORIES}/1", None),
    ],
)
def test_admin_routes_require_auth(
    client: TestClient,
    customer_headers: dict[str, str],
    method: str,
    path: str,
    payload: dict | None,
) -> None:
    kwargs = {"json": payload} if payload is not None else {}
    assert getattr(client, method)(path, **kwargs).status_code == 401
    assert (
        getattr(client, method)(path, headers=customer_headers, **kwargs).status_code
        == 403
    )


def test_dashboard_counts_and_revenue(
    seeded: Session,
    client: TestClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    email = "customer-fixture@trovexa.dev"
    _order(seeded, email, "paid", "100.00")
    _order(seeded, email, "cancelled", "50.00")

    body = client.get(f"{ADMIN}/dashboard", headers=admin_headers).json()
    assert body["product_count"] == 12
    assert body["order_count"] == 2
    assert body["low_stock_count"] == 0
    assert body["revenue"] == "100.00"
    assert body["orders_by_status"] == {
        "pending": 0,
        "paid": 1,
        "processing": 0,
        "shipped": 0,
        "delivered": 0,
        "cancelled": 1,
    }

    product_id = _product_id(seeded, "aurora-wireless-headphones")
    seeded.query(Inventory).filter_by(product_id=product_id).one().quantity = 3
    seeded.commit()
    body = client.get(f"{ADMIN}/dashboard", headers=admin_headers).json()
    assert body["low_stock_count"] == 1


def test_admin_orders_include_customer_email_and_filter(
    seeded: Session,
    client: TestClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    _order(seeded, "customer-fixture@trovexa.dev", "paid", "25.00")
    _order(seeded, "admin-fixture@trovexa.dev", "shipped", "30.00")

    body = client.get(f"{ADMIN}/orders", headers=admin_headers).json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert body["page_size"] == 12
    assert {item["customer_email"] for item in body["items"]} == {
        "customer-fixture@trovexa.dev",
        "admin-fixture@trovexa.dev",
    }
    assert all("items" in item for item in body["items"])

    filtered = client.get(
        f"{ADMIN}/orders", headers=admin_headers, params={"status": "paid"}
    ).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["status"] == "paid"
    assert client.get(
        f"{ADMIN}/orders", headers=admin_headers, params={"status": "bogus"}
    ).status_code == 422


def test_order_status_transitions(
    seeded: Session,
    client: TestClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    email = "customer-fixture@trovexa.dev"
    for current, allowed in TRANSITIONS.items():
        for target in TRANSITIONS:
            order = _order(seeded, email, current, "10.00")
            response = client.patch(
                f"{ADMIN}/orders/{order.id}",
                headers=admin_headers,
                json={"status": target},
            )
            if target in allowed:
                assert response.status_code == 200, response.text
                assert response.json()["status"] == target
            else:
                assert response.status_code == 409, response.text

    missing = client.patch(
        f"{ADMIN}/orders/99999", headers=admin_headers, json={"status": "paid"}
    )
    assert missing.status_code == 404


def test_admin_product_create_update_and_inventory(
    seeded: Session, client: TestClient, admin_headers: dict[str, str]
) -> None:
    category_id = seeded.scalar(select(Category.id).where(Category.slug == "audio"))
    payload = {
        "name": "Test Headphones",
        "slug": "test-headphones",
        "category_id": category_id,
        "description": "Admin created product",
        "price": "19.99",
        "stock": 7,
    }
    created = client.post(PRODUCTS, headers=admin_headers, json=payload)
    assert created.status_code == 201, created.text
    product_id = created.json()["id"]
    assert created.json()["stock"] == 7

    duplicate = client.post(PRODUCTS, headers=admin_headers, json=payload)
    assert duplicate.status_code == 409

    updated = client.put(
        f"{PRODUCTS}/{product_id}",
        headers=admin_headers,
        json={**payload, "name": "Renamed Headphones", "price": "24.50"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Renamed Headphones"
    assert updated.json()["price"] == "24.50"

    restocked = client.patch(
        f"{ADMIN}/products/{product_id}/inventory",
        headers=admin_headers,
        json={"quantity": 42},
    )
    assert restocked.status_code == 200, restocked.text
    assert restocked.json()["quantity"] == 42
    assert (
        client.patch(
            f"{ADMIN}/products/{product_id}/inventory",
            headers=admin_headers,
            json={"quantity": -1},
        ).status_code
        == 422
    )
    seeded.query(Inventory).filter_by(product_id=product_id).one().reserved = 10
    seeded.commit()
    assert (
        client.patch(
            f"{ADMIN}/products/{product_id}/inventory",
            headers=admin_headers,
            json={"quantity": 5},
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"{ADMIN}/products/99999/inventory",
            headers=admin_headers,
            json={"quantity": 1},
        ).status_code
        == 404
    )


def test_product_delete_rules(
    seeded: Session,
    client: TestClient,
    admin_headers: dict[str, str],
    customer_headers: dict[str, str],
) -> None:
    category_id = seeded.scalar(select(Category.id).where(Category.slug == "audio"))
    unused = client.post(
        PRODUCTS,
        headers=admin_headers,
        json={
            "name": "Unused Product",
            "slug": "unused-product",
            "category_id": category_id,
            "description": "No orders yet",
            "price": "5.00",
        },
    ).json()
    assert client.delete(f"{PRODUCTS}/{unused['id']}", headers=admin_headers).status_code == 204

    referenced_id = _product_id(seeded, "aurora-wireless-headphones")
    _order(seeded, "customer-fixture@trovexa.dev", "paid", "10.00", referenced_id)
    blocked = client.delete(f"{PRODUCTS}/{referenced_id}", headers=admin_headers)
    assert blocked.status_code == 409
    assert "order" in blocked.json()["detail"].lower()
    assert seeded.get(Product, referenced_id) is not None
    assert client.delete(f"{PRODUCTS}/99999", headers=admin_headers).status_code == 404

    in_cart_id = _product_id(seeded, "pulse-bluetooth-speaker")
    assert (
        client.post(
            "/api/cart/items",
            headers=customer_headers,
            json={"product_id": in_cart_id, "quantity": 1},
        ).status_code
        == 201
    )
    assert client.delete(f"{PRODUCTS}/{in_cart_id}", headers=admin_headers).status_code == 204
    assert client.get("/api/cart", headers=customer_headers).json()["items"] == []


def test_admin_category_crud(
    seeded: Session, client: TestClient, admin_headers: dict[str, str]
) -> None:
    payload = {"name": "New Category", "slug": "new-category", "description": "Test"}
    created = client.post(CATEGORIES, headers=admin_headers, json=payload)
    assert created.status_code == 201, created.text
    category_id = created.json()["id"]
    assert created.json()["name"] == "New Category"

    assert client.post(CATEGORIES, headers=admin_headers, json=payload).status_code == 409

    updated = client.put(
        f"{CATEGORIES}/{category_id}",
        headers=admin_headers,
        json={**payload, "name": "Renamed Category"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Renamed Category"

    in_use_id = seeded.scalar(select(Category.id).where(Category.slug == "audio"))
    blocked = client.delete(f"{CATEGORIES}/{in_use_id}", headers=admin_headers)
    assert blocked.status_code == 409
    assert client.delete(f"{CATEGORIES}/{category_id}", headers=admin_headers).status_code == 204
    assert client.delete(f"{CATEGORIES}/99999", headers=admin_headers).status_code == 404
