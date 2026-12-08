import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Product

PASSWORD = "Customer123!Pass"


@pytest.fixture
def seeded(db: Session) -> Session:
    seed_development_data(db)
    return db


def _product_id(db: Session, slug: str = "aurora-wireless-headphones") -> int:
    return db.query(Product).filter_by(slug=slug).one().id


def _headers_for(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": PASSWORD, "full_name": email.split("@")[0]},
    )
    assert response.status_code == 201, response.text
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_create_and_list_reviews(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded)
    response = client.post(
        f"/api/products/{product_id}/reviews",
        headers=customer_headers,
        json={"rating": 5, "title": "Great sound", "body": "Battery lasts all day."},
    )
    assert response.status_code == 201, response.text
    review = response.json()
    assert review["rating"] == 5
    assert review["reviewer"] == "Fixture User"
    assert "email" not in review
    assert "user_id" not in review

    response = client.get(f"/api/products/{product_id}/reviews")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == review["id"]

    detail = client.get(f"/api/products/{product_id}").json()
    assert detail["review_count"] == 1
    assert detail["avg_rating"] == 5.0


def test_duplicate_review_conflicts(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded)
    payload = {"rating": 4, "title": None, "body": "Solid."}
    assert (
        client.post(
            f"/api/products/{product_id}/reviews", headers=customer_headers, json=payload
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/products/{product_id}/reviews", headers=customer_headers, json=payload
        ).status_code
        == 409
    )


def test_review_validation(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    product_id = _product_id(seeded)
    for payload in (
        {"rating": 0, "body": "Too low"},
        {"rating": 6, "body": "Too high"},
        {"rating": 5, "body": "   "},
    ):
        response = client.post(
            f"/api/products/{product_id}/reviews", headers=customer_headers, json=payload
        )
        assert response.status_code == 422


def test_review_requires_auth(seeded: Session, client: TestClient) -> None:
    product_id = _product_id(seeded)
    response = client.post(
        f"/api/products/{product_id}/reviews", json={"rating": 5, "body": "Nice"}
    )
    assert response.status_code == 401


def test_reviews_paginate_newest_first(seeded: Session, client: TestClient) -> None:
    product_id = _product_id(seeded)
    ids = []
    for email in (
        "reviewer1@trovexa.dev",
        "reviewer2@trovexa.dev",
        "reviewer3@trovexa.dev",
    ):
        headers = _headers_for(client, email)
        response = client.post(
            f"/api/products/{product_id}/reviews",
            headers=headers,
            json={"rating": 4, "body": f"Review from {email}"},
        )
        assert response.status_code == 201, response.text
        ids.append(response.json()["id"])

    body = client.get(
        f"/api/products/{product_id}/reviews", params={"page": 1, "page_size": 2}
    ).json()
    assert body["total"] == 3
    assert [item["id"] for item in body["items"]] == [ids[2], ids[1]]

    body = client.get(
        f"/api/products/{product_id}/reviews", params={"page": 2, "page_size": 2}
    ).json()
    assert [item["id"] for item in body["items"]] == [ids[0]]


def test_reviews_for_missing_product_are_404(
    seeded: Session, client: TestClient, customer_headers: dict[str, str]
) -> None:
    assert client.get("/api/products/999999/reviews").status_code == 404
    assert (
        client.post(
            "/api/products/999999/reviews",
            headers=customer_headers,
            json={"rating": 5, "body": "Nice"},
        ).status_code
        == 404
    )
