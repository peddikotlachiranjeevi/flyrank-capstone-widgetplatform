import json

import pytest

import app.api.routes.public as public_routes


def _owner_token(client, email="public-owner@example.com"):
    response = client.post(
        "/api/v1/auth/signup",
        json={"name": "Public Owner", "email": email, "password": "correct-horse-battery-42"},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _widget(client, email="public-owner@example.com"):
    token = _owner_token(client, email)
    response = client.post(
        "/api/v1/widgets",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Contact us",
            "description": "Send us a message",
            "widget_type": "contact",
            "button_text": "Send",
            "fields": [
                {"key": "name", "label": "Name", "type": "text", "required": True},
                {"key": "email", "label": "Email", "type": "email", "required": True},
                {"key": "message", "label": "Message", "type": "textarea", "required": False},
            ],
            "allowed_origins": ["http://localhost:5500"],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture(autouse=True)
def clear_public_rate_limiter():
    public_routes._RATE_BUCKETS.clear()


@pytest.fixture
def no_geo(monkeypatch):
    async def _lookup(_ip):
        return None, None
    monkeypatch.setattr(public_routes, "lookup_geo", _lookup)


def test_config_has_cors_cache_and_etag(client):
    widget = _widget(client)
    url = f"/api/v1/public/widgets/{widget['public_id']}/config"
    response = client.get(url, headers={"Origin": "http://localhost:5500"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "max-age=60" in response.headers["cache-control"]
    assert response.json()["title"] == "Contact us"
    cached = client.get(url, headers={"Origin": "http://localhost:5500", "If-None-Match": response.headers["etag"]})
    assert cached.status_code == 304


def test_widget_script_and_versioned_asset_are_cacheable(client):
    widget = _widget(client)
    script = client.get("/widget.js", params={"id": widget["public_id"]})
    assert script.status_code == 200
    assert "widget.v1.js" in script.text
    assert "max-age=60" in script.headers["cache-control"]
    asset = client.get("/assets/widget.v1.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]
    assert "honeypot" in asset.text.lower() or "website" in asset.text


def test_preflight_and_cross_origin_submission(client, monkeypatch, no_geo):
    widget = _widget(client)
    public_id = widget["public_id"]
    headers = {
        "Origin": "http://localhost:5500",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    preflight = client.options(f"/api/v1/public/widgets/{public_id}/submissions", headers=headers)
    assert preflight.status_code == 204
    assert preflight.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "POST" in preflight.headers["access-control-allow-methods"]

    response = client.post(
        f"/api/v1/public/widgets/{public_id}/submissions",
        headers={"Origin": "http://localhost:5500"},
        json={"data": {"name": "A Visitor", "email": "visitor@example.com", "message": "Hello"}},
    )
    assert response.status_code == 201, response.text
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert response.json()["status"] == "accepted"


def test_public_submission_rejects_bad_origin_and_invalid_fields(client, no_geo):
    widget = _widget(client)
    endpoint = f"/api/v1/public/widgets/{widget['public_id']}/submissions"
    denied = client.post(endpoint, headers={"Origin": "https://evil.example"}, json={"data": {"name": "A", "email": "a@example.com"}})
    assert denied.status_code == 403
    missing = client.post(endpoint, headers={"Origin": "http://localhost:5500"}, json={"data": {"name": "A"}})
    assert missing.status_code == 422
    unknown = client.post(endpoint, headers={"Origin": "http://localhost:5500"}, json={"data": {"name": "A", "email": "a@example.com", "admin": "true"}})
    assert unknown.status_code == 422
    invalid_email = client.post(endpoint, headers={"Origin": "http://localhost:5500"}, json={"data": {"name": "A", "email": "not-an-email"}})
    assert invalid_email.status_code == 422


def test_oversized_payload_returns_413(client):
    widget = _widget(client)
    endpoint = f"/api/v1/public/widgets/{widget['public_id']}/submissions"
    body = json.dumps({"data": {"name": "A", "email": "a@example.com", "message": "x" * 20_000}})
    response = client.post(endpoint, content=body, headers={"Content-Type": "application/json", "Origin": "http://localhost:5500"})
    assert response.status_code == 413


def test_honeypot_is_silently_accepted_and_rate_limit_returns_429(client, monkeypatch, no_geo):
    widget = _widget(client)
    endpoint = f"/api/v1/public/widgets/{widget['public_id']}/submissions"
    monkeypatch.setattr(public_routes, "SUBMISSION_LIMIT", 2)
    headers = {"Origin": "http://localhost:5500"}
    spam = client.post(endpoint, headers=headers, json={"data": {"name": "Bot", "email": "bot@example.com"}, "website": "https://spam.example"})
    assert spam.status_code == 202
    public_routes._RATE_BUCKETS.clear()
    payload = {"data": {"name": "Visitor", "email": "visitor@example.com"}}
    assert client.post(endpoint, headers=headers, json=payload).status_code == 201
    assert client.post(endpoint, headers=headers, json=payload).status_code == 201
    limited = client.post(endpoint, headers=headers, json=payload)
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == str(public_routes.RATE_WINDOW_SECONDS)


def test_geo_provider_fallback_and_total_failure(monkeypatch):
    async def provider_a_down(_ip):
        raise RuntimeError("provider A unavailable")
    async def provider_b_ok(_ip):
        return "India", "Hyderabad"
    monkeypatch.setattr(public_routes, "_lookup_provider_a", provider_a_down)
    monkeypatch.setattr(public_routes, "_lookup_provider_b", provider_b_ok)
    assert asyncio_run(public_routes.lookup_geo("8.8.8.8")) == ("India", "Hyderabad")

    async def provider_b_down(_ip):
        raise RuntimeError("provider B unavailable")
    monkeypatch.setattr(public_routes, "_lookup_provider_b", provider_b_down)
    assert asyncio_run(public_routes.lookup_geo("8.8.8.8")) == (None, None)


def asyncio_run(awaitable):
    import asyncio
    return asyncio.run(awaitable)


def test_notification_failure_does_not_break_submission(client, monkeypatch, no_geo):
    def fail_notification(_payload):
        raise RuntimeError("simulated notification failure")
    monkeypatch.setattr(public_routes, "send_confirmation_notification", fail_notification)
    widget = _widget(client)
    response = client.post(
        f"/api/v1/public/widgets/{widget['public_id']}/submissions",
        headers={"Origin": "http://localhost:5500"},
        json={"data": {"name": "Visitor", "email": "visitor@example.com"}},
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "accepted"