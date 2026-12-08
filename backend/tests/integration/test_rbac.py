from fastapi.testclient import TestClient

DASHBOARD = "/api/admin/dashboard"


def test_customer_cannot_access_admin(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    assert client.get(DASHBOARD, headers=customer_headers).status_code == 403


def test_admin_can_access_admin(client: TestClient, admin_headers: dict[str, str]) -> None:
    response = client.get(DASHBOARD, headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == {
        "product_count": 0,
        "order_count": 0,
        "low_stock_count": 0,
        "revenue": "0.00",
        "orders_by_status": {
            "pending": 0,
            "paid": 0,
            "processing": 0,
            "shipped": 0,
            "delivered": 0,
            "cancelled": 0,
        },
    }


def test_anonymous_admin_is_401(client: TestClient) -> None:
    assert client.get(DASHBOARD).status_code == 401
