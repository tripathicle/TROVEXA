from fastapi.testclient import TestClient


def test_security_headers_on_json_responses(client):
    res = client.get("/health")

    assert res.status_code == 200
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "no-referrer"
    assert res.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert res.headers["Content-Security-Policy"] == "default-src 'none'"
    assert "Strict-Transport-Security" not in res.headers


def test_security_headers_add_hsts_over_https():
    from app.main import create_app

    with TestClient(create_app(), base_url="https://testserver") as https_client:
        res = https_client.get("/health")

    assert "Strict-Transport-Security" in res.headers
    assert "max-age=" in res.headers["Strict-Transport-Security"]


def test_security_headers_on_error_responses(client):
    res = client.get("/api/does-not-exist")

    assert res.status_code == 404
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["Content-Security-Policy"] == "default-src 'none'"
