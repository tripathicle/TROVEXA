import socket

import pytest
from fastapi.testclient import TestClient

WAF = "/api/waf-lab"


@pytest.fixture
def waf_client(session_factory):
    from app.core.config import Settings
    from app.db.base import get_db
    from app.main import create_app

    app = create_app(Settings(enable_waf_lab=True))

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


def test_waf_lab_disabled_returns_404(client: TestClient) -> None:
    assert client.get(f"{WAF}/rules").status_code == 404


def test_rules_are_cases_not_results(waf_client: TestClient) -> None:
    res = waf_client.get(f"{WAF}/rules")

    assert res.status_code == 200
    body = res.json()
    categories = {case["category"] for case in body["cases"]}
    assert categories == {"sqli", "xss", "protocol", "body", "custom", "rate"}
    assert all(case["payload"] and case["expected"] for case in body["cases"])
    assert "test cases" in body["note"].lower()


def test_payload_echo_is_escaped_and_not_executed(waf_client: TestClient) -> None:
    res = waf_client.post(
        f"{WAF}/payload", json={"category": "xss", "value": "<script>alert(1)</script>"}
    )

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["category"] == "xss"
    assert body["value_escaped"] == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert body["executed"] is False
    assert body["request_id"]
    assert body["client_ip"]


@pytest.mark.parametrize(
    "payload",
    [
        {"category": "rce", "value": "id"},
        {"category": "sqli", "value": "x" * 513},
    ],
)
def test_payload_allowlist(waf_client: TestClient, payload: dict) -> None:
    assert waf_client.post(f"{WAF}/payload", json=payload).status_code == 422


def test_echo_escapes_and_hides_secrets(waf_client: TestClient) -> None:
    res = waf_client.get(
        f"{WAF}/echo",
        params={"q": "<script>alert(1)</script>"},
        headers={
            "Authorization": "Bearer secret-token",
            "Cookie": "refresh_token=secret-cookie",
            "User-Agent": "waf-lab-test",
            "X-TROVEXA-Block": "true",
        },
    )

    assert res.status_code == 200
    body = res.json()
    assert body["query"]["q"] == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert body["headers"]["x-trovexa-block"] == "true"
    assert "authorization" not in body["headers"]
    assert "cookie" not in body["headers"]
    assert "secret-token" not in res.text
    assert "secret-cookie" not in res.text
    assert body["method"] == "GET"


def test_echo_post_reports_body_length(waf_client: TestClient) -> None:
    res = waf_client.post(f"{WAF}/echo", content=b"1234567890")

    assert res.status_code == 200
    assert res.json()["method"] == "POST"
    assert res.json()["body_length"] == 10


def test_echo_truncates_long_values(waf_client: TestClient) -> None:
    res = waf_client.get(f"{WAF}/echo", params={"q": "a" * 400})

    assert res.status_code == 200
    assert len(res.json()["query"]["q"]) <= 200


def test_no_outbound_network_calls(waf_client: TestClient, monkeypatch) -> None:
    def _forbidden(*args, **kwargs):
        raise AssertionError("waf-lab must not open outbound connections")

    monkeypatch.setattr(socket.socket, "connect", _forbidden)

    assert (
        waf_client.post(
            f"{WAF}/payload", json={"category": "sqli", "value": "' OR 1=1"}
        ).status_code
        == 200
    )
    assert waf_client.get(f"{WAF}/echo").status_code == 200


def test_rate_limit(waf_client: TestClient) -> None:
    from app.core.rate_limit import limiter

    previous = limiter.enabled
    limiter.enabled = True
    limiter.reset()
    try:
        statuses = [waf_client.post(f"{WAF}/rate-limit").status_code for _ in range(6)]
    finally:
        limiter.enabled = previous
        limiter.reset()

    assert statuses[0] == 200
    assert statuses[-1] == 429
