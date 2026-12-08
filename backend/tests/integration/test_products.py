from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Category, Product

PRODUCTS = "/api/products"
CATEGORIES = "/api/categories"


@pytest.fixture
def seeded(db: Session) -> Session:
    seed_development_data(db)
    return db


def test_list_products_paginates_and_totals(seeded: Session, client: TestClient) -> None:
    response = client.get(PRODUCTS)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 12
    assert body["page"] == 1
    assert body["page_size"] == 12
    assert len(body["items"]) == 12

    response = client.get(PRODUCTS, params={"page": 3, "page_size": 5})
    body = response.json()
    assert body["total"] == 12
    assert body["page"] == 3
    assert len(body["items"]) == 2


def test_search_and_category_filter(seeded: Session, client: TestClient) -> None:
    response = client.get(PRODUCTS, params={"q": "HEADPHONES"})
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Aurora Wireless Headphones"

    response = client.get(PRODUCTS, params={"category": "audio"})
    body = response.json()
    assert body["total"] == 3
    assert {item["category"]["slug"] for item in body["items"]} == {"audio"}


def test_sorting(seeded: Session, client: TestClient) -> None:
    response = client.get(PRODUCTS, params={"sort": "price_asc", "page_size": 100})
    prices = [Decimal(item["price"]) for item in response.json()["items"]]
    assert prices == sorted(prices)

    response = client.get(PRODUCTS, params={"sort": "price_desc", "page_size": 100})
    prices = [Decimal(item["price"]) for item in response.json()["items"]]
    assert prices == sorted(prices, reverse=True)

    response = client.get(PRODUCTS, params={"sort": "name", "page_size": 100})
    names = [item["name"] for item in response.json()["items"]]
    assert names == sorted(names)


def test_product_detail(seeded: Session, client: TestClient) -> None:
    product = seeded.query(Product).filter_by(slug="aurora-wireless-headphones").one()
    response = client.get(f"{PRODUCTS}/{product.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Aurora Wireless Headphones"
    assert body["category"]["slug"] == "audio"
    assert body["stock"] == 40
    assert body["avg_rating"] == 0
    assert body["review_count"] == 0
    assert "description" in body


def test_inactive_and_missing_products_are_hidden(
    seeded: Session, client: TestClient
) -> None:
    category = seeded.query(Category).filter_by(slug="audio").one()
    inactive = Product(
        category_id=category.id,
        name="Retired Headset",
        slug="retired-headset",
        description="No longer sold",
        price=Decimal("10.00"),
        is_active=False,
    )
    seeded.add(inactive)
    seeded.commit()

    assert client.get(f"{PRODUCTS}/{inactive.id}").status_code == 404
    assert client.get(f"{PRODUCTS}/999999").status_code == 404

    body = client.get(PRODUCTS, params={"page_size": 100}).json()
    assert body["total"] == 12
    assert all(item["slug"] != "retired-headset" for item in body["items"])


def test_categories_are_ordered(seeded: Session, client: TestClient) -> None:
    response = client.get(CATEGORIES)
    assert response.status_code == 200
    names = [category["name"] for category in response.json()]
    assert names == sorted(names)
    assert len(names) == 4
