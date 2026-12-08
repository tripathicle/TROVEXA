def test_health_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert res.headers["X-Request-ID"]


def test_health_reuses_supplied_request_id(client):
    res = client.get("/health", headers={"X-Request-ID": "waf-correlation-123"})
    assert res.headers["X-Request-ID"] == "waf-correlation-123"
