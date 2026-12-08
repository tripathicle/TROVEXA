import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.models import AuthEvent, RefreshToken

PASSWORD = "Customer123!Pass"
NEW_PASSWORD = "NewCustomer456!Pass"

REGISTER = "/api/auth/register"
LOGIN = "/api/auth/login"
REFRESH = "/api/auth/refresh"
LOGOUT = "/api/auth/logout"
ME = "/api/auth/me"
CHANGE_PASSWORD = "/api/auth/change-password"


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    limiter.reset()
    yield
    limiter.reset()


def register(client: TestClient, email: str) -> None:
    response = client.post(
        REGISTER,
        json={"email": email, "password": PASSWORD, "full_name": "Test User"},
    )
    assert response.status_code == 201, response.text


def login(client: TestClient, email: str, password: str = PASSWORD) -> dict:
    return client.post(LOGIN, json={"email": email, "password": password})


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def csrf_headers(csrf: str) -> dict[str, str]:
    return {"X-CSRF-Token": csrf}


def test_register_login_me_refresh_logout(client: TestClient, db: Session) -> None:
    response = client.post(
        REGISTER,
        json={
            "email": "  Buyer@TROVEXA.dev ",
            "password": PASSWORD,
            "full_name": "  Test Buyer ",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["email"] == "buyer@trovexa.dev"

    response = login(client, "buyer@trovexa.dev")
    assert response.status_code == 200, response.text
    access_token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"
    first_refresh = client.cookies.get("refresh_token")
    first_csrf = client.cookies.get("csrf_token")
    assert first_refresh and first_csrf

    response = client.get(ME, headers=auth_headers(access_token))
    assert response.status_code == 200
    assert response.json()["email"] == "buyer@trovexa.dev"
    assert response.json()["role"] == "customer"

    response = client.post(REFRESH, headers=csrf_headers(first_csrf))
    assert response.status_code == 200, response.text
    assert response.json()["access_token"]
    second_refresh = client.cookies.get("refresh_token")
    assert second_refresh and second_refresh != first_refresh

    response = client.post(LOGOUT, headers=csrf_headers(client.cookies.get("csrf_token")))
    assert response.status_code == 204

    response = client.post(
        REFRESH,
        headers=csrf_headers(client.cookies.get("csrf_token") or first_csrf),
        cookies={"refresh_token": second_refresh, "csrf_token": first_csrf},
    )
    assert response.status_code == 401

    events = db.scalar(select(func.count()).select_from(AuthEvent))
    assert events and events >= 3


def test_refresh_reuse_revokes_family(client: TestClient, db: Session) -> None:
    register(client, "reuse@trovexa.dev")
    assert login(client, "reuse@trovexa.dev").status_code == 200
    first_refresh = client.cookies.get("refresh_token")
    first_csrf = client.cookies.get("csrf_token")

    response = client.post(REFRESH, headers=csrf_headers(first_csrf))
    assert response.status_code == 200
    second_refresh = client.cookies.get("refresh_token")
    second_csrf = client.cookies.get("csrf_token")
    assert second_refresh != first_refresh

    response = client.post(
        REFRESH,
        headers=csrf_headers(second_csrf),
        cookies={"refresh_token": first_refresh, "csrf_token": second_csrf},
    )
    assert response.status_code == 401

    response = client.post(
        REFRESH,
        headers=csrf_headers(second_csrf),
        cookies={"refresh_token": second_refresh, "csrf_token": second_csrf},
    )
    assert response.status_code == 401

    active = db.scalar(
        select(func.count())
        .select_from(RefreshToken)
        .where(RefreshToken.revoked_at.is_(None))
    )
    assert active == 0


def test_refresh_requires_csrf(client: TestClient) -> None:
    register(client, "csrf@trovexa.dev")
    assert login(client, "csrf@trovexa.dev").status_code == 200

    response = client.post(REFRESH)
    assert response.status_code == 403

    response = client.post(
        REFRESH, headers={"X-CSRF-Token": "not-the-cookie-value"}
    )
    assert response.status_code == 403


def test_change_password_revokes_sessions(client: TestClient) -> None:
    register(client, "rotate@trovexa.dev")
    response = login(client, "rotate@trovexa.dev")
    access_token = response.json()["access_token"]
    refresh_token = client.cookies.get("refresh_token")
    csrf_token = client.cookies.get("csrf_token")

    response = client.post(
        CHANGE_PASSWORD,
        headers=auth_headers(access_token),
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert response.status_code == 204

    response = client.post(
        REFRESH,
        headers=csrf_headers(csrf_token),
        cookies={"refresh_token": refresh_token, "csrf_token": csrf_token},
    )
    assert response.status_code == 401

    assert login(client, "rotate@trovexa.dev", PASSWORD).status_code == 401
    assert login(client, "rotate@trovexa.dev", NEW_PASSWORD).status_code == 200


def test_login_rate_limit_returns_429(client: TestClient) -> None:
    previous_enabled = limiter.enabled
    limiter.enabled = True
    limiter.reset()
    try:
        statuses = [
            client.post(
                LOGIN, json={"email": "nobody@trovexa.dev", "password": "wrong"}
            ).status_code
            for _ in range(6)
        ]
    finally:
        limiter.enabled = previous_enabled
        limiter.reset()
    assert statuses[-1] == 429
    assert 401 in statuses


def test_duplicate_email_conflicts(client: TestClient) -> None:
    register(client, "dup@trovexa.dev")
    response = client.post(
        REGISTER,
        json={"email": "dup@trovexa.dev", "password": PASSWORD, "full_name": "Test User"},
    )
    assert response.status_code == 409


def test_me_requires_valid_token(client: TestClient) -> None:
    assert client.get(ME).status_code == 401
    assert client.get(ME, headers=auth_headers("garbage")).status_code == 401
