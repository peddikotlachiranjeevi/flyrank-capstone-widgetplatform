def _signup(client, email: str, name: str = "Test Owner") -> str:
    response = client.post(
        "/api/v1/auth/signup",
        json={"name": name, "email": email, "password": "correct-horse-battery-42"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert "password" not in body["tenant"]
    assert body["token_type"] == "bearer"
    return body["access_token"]


def test_signup_login_and_widget_crud_are_tenant_isolated(client):
    token_a = _signup(client, "owner-a@example.com", "Owner A")
    token_b = _signup(client, "owner-b@example.com", "Owner B")

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner-a@example.com", "password": "correct-horse-battery-42"},
    )
    assert login.status_code == 200

    unauthenticated = client.get("/api/v1/widgets")
    assert unauthenticated.status_code == 401

    create = client.post(
        "/api/v1/widgets",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Newsletter signup",
            "widget_type": "signup",
            "button_text": "Join",
            "fields": [{"key": "email", "label": "Email", "type": "email", "required": True}],
            "allowed_origins": ["http://localhost:5500"],
        },
    )
    assert create.status_code == 201, create.text
    widget = create.json()
    widget_id = widget["id"]
    assert "widget.js?id=" in widget["embed_snippet"]

    list_a = client.get("/api/v1/widgets", headers={"Authorization": f"Bearer {token_a}"})
    assert list_a.status_code == 200
    assert len(list_a.json()) == 1

    list_b = client.get("/api/v1/widgets", headers={"Authorization": f"Bearer {token_b}"})
    assert list_b.status_code == 200
    assert list_b.json() == []

    cross_tenant_read = client.get(
        f"/api/v1/widgets/{widget_id}", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert cross_tenant_read.status_code == 404

    cross_tenant_update = client.patch(
        f"/api/v1/widgets/{widget_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"title": "Hijack attempt"},
    )
    assert cross_tenant_update.status_code == 404

    update = client.patch(
        f"/api/v1/widgets/{widget_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "Updated newsletter"},
    )
    assert update.status_code == 200
    assert update.json()["title"] == "Updated newsletter"
    assert update.json()["version"] == 2

    delete = client.delete(
        f"/api/v1/widgets/{widget_id}", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert delete.status_code == 204


def test_signup_rejects_short_password_and_duplicate_email(client):
    short_password = client.post(
        "/api/v1/auth/signup",
        json={"name": "Owner", "email": "short@example.com", "password": "short"},
    )
    assert short_password.status_code == 422

    _signup(client, "duplicate@example.com")
    duplicate = client.post(
        "/api/v1/auth/signup",
        json={"name": "Another Owner", "email": "duplicate@example.com", "password": "correct-horse-battery-42"},
    )
    assert duplicate.status_code == 409


def test_widget_rejects_invalid_origin_and_duplicate_field_keys(client):
    token = _signup(client, "validation@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    invalid_origin = client.post(
        "/api/v1/widgets",
        headers=headers,
        json={"title": "Bad origin", "allowed_origins": ["https://example.com/path"]},
    )
    assert invalid_origin.status_code == 422

    duplicate_fields = client.post(
        "/api/v1/widgets",
        headers=headers,
        json={
            "title": "Duplicate fields",
            "fields": [
                {"key": "email", "label": "Email", "type": "email"},
                {"key": "EMAIL", "label": "Other email", "type": "text"},
            ],
        },
    )
    assert duplicate_fields.status_code == 422