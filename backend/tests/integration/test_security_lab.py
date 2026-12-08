import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

PASSWORD = "Customer123!Pass"
LAB = "/api/security-lab"

PNG = b"\x89PNG\r\n\x1a\n" + b"fixture"


@pytest.fixture
def lab_client(session_factory):
    from app.core.config import Settings
    from app.db.base import get_db
    from app.main import create_app

    app = create_app(Settings(enable_security_lab=True))

    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register(client: TestClient, email: str) -> dict[str, str]:
    assert (
        client.post(
            "/api/auth/register",
            json={"email": email, "password": PASSWORD, "full_name": "Lab User"},
        ).status_code
        == 201
    )
    login = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_security_lab_disabled_returns_404(client: TestClient) -> None:
    assert client.get(f"{LAB}/info").status_code == 404


def test_production_rejects_enabling_lab() -> None:
    from app.core.config import Settings

    with pytest.raises(ValueError):
        Settings(environment="production", enable_security_lab=True)


def test_info_lists_fixtures(lab_client: TestClient) -> None:
    res = lab_client.get(f"{LAB}/info")

    assert res.status_code == 200
    fixtures = res.json()["fixtures"]
    assert fixtures
    assert all("name" in item and "description" in item for item in fixtures)


def test_sqli_is_parameterized(lab_client: TestClient, db) -> None:
    from decimal import Decimal

    from app.models import Category, Product

    category = Category(name="Audio", slug="audio")
    db.add(category)
    db.flush()
    db.add(
        Product(
            category_id=category.id,
            name="Aurora Headphones",
            slug="aurora-headphones",
            description="Over-ear",
            price=Decimal("129.99"),
        )
    )
    db.commit()

    hit = lab_client.get(f"{LAB}/sqli", params={"q": "aurora"})
    assert hit.status_code == 200
    assert hit.json()["matches"] == ["Aurora Headphones"]
    assert hit.json()["parameterized"] is True

    bypass = lab_client.get(f"{LAB}/sqli", params={"q": "' OR '1'='1"})
    assert bypass.status_code == 200
    assert bypass.json()["matches"] == []
    assert bypass.json()["input"] == "' OR '1'='1"


def test_xss_reflect_escapes(lab_client: TestClient) -> None:
    payload = "<script>alert(1)</script>"
    res = lab_client.get(f"{LAB}/xss/reflect", params={"q": payload})

    assert res.status_code == 200
    body = res.json()
    assert body["input"] == payload
    assert body["encoded"] == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert res.headers["content-type"].startswith("application/json")


def test_xss_notes_roundtrip(lab_client: TestClient) -> None:
    headers = register(lab_client, "lab-note@trovexa.dev")
    payload = '<img src=x onerror="alert(1)">'

    created = lab_client.post(f"{LAB}/xss/notes", headers=headers, json={"content": payload})
    assert created.status_code == 201, created.text
    assert created.json()["content"] == payload

    listed = lab_client.get(f"{LAB}/xss/notes", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["items"][0]["content"] == payload

    assert lab_client.get(f"{LAB}/xss/notes").status_code == 401


def test_csrf_protected_requires_matching_token(lab_client: TestClient) -> None:
    token_res = lab_client.get(f"{LAB}/csrf/token")
    assert token_res.status_code == 200
    token = token_res.json()["csrf_token"]
    assert lab_client.cookies.get("csrf_token") == token

    assert lab_client.post(f"{LAB}/csrf/protected").status_code == 403
    assert (
        lab_client.post(
            f"{LAB}/csrf/protected", headers={"X-CSRF-Token": "wrong"}
        ).status_code
        == 403
    )
    ok = lab_client.post(f"{LAB}/csrf/protected", headers={"X-CSRF-Token": token})
    assert ok.status_code == 200


def test_idor_items_scoped_to_owner(lab_client: TestClient, db) -> None:
    from app.models import LabItem, User

    owner = register(lab_client, "idor-owner@trovexa.dev")
    other = register(lab_client, "idor-other@trovexa.dev")

    owner_id = lab_client.get("/api/auth/me", headers=owner).json()["id"]
    other_id = lab_client.get("/api/auth/me", headers=other).json()["id"]

    mine = LabItem(owner_id=owner_id, name="mine", secret_note="owner only")
    theirs = LabItem(owner_id=other_id, name="theirs", secret_note="other secret")
    db.add_all([mine, theirs])
    db.commit()
    db.refresh(theirs)

    listing = lab_client.get(f"{LAB}/idor/items", headers=owner)
    assert listing.status_code == 200
    assert [item["name"] for item in listing.json()["items"]] == ["mine"]

    assert lab_client.get(f"{LAB}/idor/items/{theirs.id}", headers=owner).status_code == 404
    assert lab_client.get(f"{LAB}/idor/items", headers=other).json()["items"][0]["name"] == "theirs"

    user = db.scalar(select(User).where(User.id == owner_id))
    assert user is not None


def test_bola_order_scoped_to_owner(lab_client: TestClient, db) -> None:
    from decimal import Decimal

    from app.models import Order, User

    owner = register(lab_client, "bola-owner@trovexa.dev")
    register(lab_client, "bola-other@trovexa.dev")
    owner_id = lab_client.get("/api/auth/me", headers=owner).json()["id"]

    other_user = db.scalar(select(User).where(User.email == "bola-other@trovexa.dev"))
    assert other_user is not None
    foreign = Order(
        user_id=other_user.id,
        total=Decimal("10.00"),
        shipping_address="1 Other St",
    )
    own = Order(user_id=owner_id, total=Decimal("20.00"), shipping_address="1 Own St")
    db.add_all([foreign, own])
    db.commit()
    db.refresh(foreign)
    db.refresh(own)

    assert lab_client.get(f"{LAB}/bola/orders/{foreign.id}", headers=owner).status_code == 404
    assert lab_client.get(f"{LAB}/bola/orders/{own.id}", headers=owner).status_code == 200


def test_jwt_inspect_rejects_tampered_and_expired(lab_client: TestClient) -> None:
    from datetime import timedelta

    from app.core.security import create_access_token

    token = create_access_token("42", "customer")
    valid = lab_client.post(f"{LAB}/jwt/inspect", json={"token": token})
    assert valid.status_code == 200
    assert valid.json()["valid"] is True
    assert valid.json()["claims"]["sub"] == "42"

    tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    assert lab_client.post(f"{LAB}/jwt/inspect", json={"token": tampered}).json()["valid"] is False
    assert lab_client.post(f"{LAB}/jwt/inspect", json={"token": "garbage"}).json()["valid"] is False

    expired = create_access_token("42", "customer", timedelta(seconds=-5))
    assert lab_client.post(f"{LAB}/jwt/inspect", json={"token": expired}).json()["valid"] is False


def test_upload_validation(lab_client: TestClient) -> None:
    ok = lab_client.post(
        f"{LAB}/upload", files={"file": ("photo.png", PNG, "image/png")}
    )
    assert ok.status_code == 200, ok.text
    assert ok.json() == {
        "filename": "photo.png",
        "content_type": "image/png",
        "size": len(PNG),
        "validated": True,
    }

    bad_type = lab_client.post(
        f"{LAB}/upload", files={"file": ("notes.txt", b"hello", "text/plain")}
    )
    assert bad_type.status_code == 400

    traversal = lab_client.post(
        f"{LAB}/upload", files={"file": ("../photo.png", PNG, "image/png")}
    )
    assert traversal.status_code == 400


def test_files_resolver_rejects_traversal(lab_client: TestClient) -> None:
    ok = lab_client.get(f"{LAB}/files", params={"name": "README.txt"})
    assert ok.status_code == 200
    assert "safe fixture" in ok.json()["content"].lower()

    assert lab_client.get(f"{LAB}/files", params={"name": "../README.txt"}).status_code == 400
    assert lab_client.get(f"{LAB}/files", params={"name": "missing.txt"}).status_code == 404


def test_rate_limit_ping(lab_client: TestClient) -> None:
    from app.core.rate_limit import limiter

    previous = limiter.enabled
    limiter.enabled = True
    limiter.reset()
    try:
        statuses = [lab_client.post(f"{LAB}/rate-limit/ping").status_code for _ in range(6)]
    finally:
        limiter.enabled = previous
        limiter.reset()

    assert statuses[-1] == 429
    assert statuses[0] == 200


def test_validate_demo(lab_client: TestClient) -> None:
    valid = {
        "email": "demo@trovexa.dev",
        "quantity": 3,
        "username": "valid_user",
        "url": "https://example.com/item",
    }
    assert lab_client.post(f"{LAB}/validate", json=valid).status_code == 200

    for field, value in [
        ("email", "not-an-email"),
        ("quantity", 0),
        ("quantity", 11),
        ("username", "AB"),
        ("url", "ftp://example.com"),
    ]:
        payload = dict(valid)
        payload[field] = value
        assert lab_client.post(f"{LAB}/validate", json=payload).status_code == 422, field


def test_cors_and_headers_info(lab_client: TestClient) -> None:
    cors = lab_client.get(f"{LAB}/cors", headers={"Origin": "http://localhost:5173"})
    assert cors.status_code == 200
    assert cors.json()["request_origin"] == "http://localhost:5173"
    assert "http://localhost:5173" in cors.json()["allowed_origins"]

    headers = lab_client.get(f"{LAB}/headers")
    assert headers.status_code == 200
    assert headers.json()["X-Content-Type-Options"] == "nosniff"
