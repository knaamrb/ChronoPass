from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_index_serves_frontend_with_security_headers():
    resp = client.get("/")

    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "").lower()
    assert "ChronoPass" in resp.text
    assert resp.headers.get("cache-control", "").lower() == "no-store"
    assert resp.headers.get("x-content-type-options", "").lower() == "nosniff"
    csp = resp.headers.get("content-security-policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp


def test_static_assets_are_served():
    css_resp = client.get("/static/styles.css")
    js_resp = client.get("/static/app.js")

    assert css_resp.status_code == 200
    assert "text/css" in css_resp.headers.get("content-type", "").lower()

    assert js_resp.status_code == 200
    assert "javascript" in js_resp.headers.get("content-type", "").lower()
