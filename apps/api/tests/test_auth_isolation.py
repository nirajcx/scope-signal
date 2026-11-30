from fastapi.testclient import TestClient

from scopesignal.main import create_app


def _signup(
    client: TestClient, email: str, first_name: str = "Ada"
) -> tuple[str, str, dict]:
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": "password123",
            "first_name": first_name,
            "last_name": "Lovelace",
            "gender": "female",
            "age": 28,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    return data["access_token"], data["refresh_token"], data["user"]


def test_auth_lifecycle_and_profile_update() -> None:
    client = TestClient(create_app())
    token, refresh_tok, _ = _signup(client, "ada@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    refreshed = client.post("/api/auth/refresh", json={"refresh_token": refresh_tok})
    assert refreshed.status_code == 200
    token = refreshed.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "ada@example.com"

    updated = client.patch(
        "/api/auth/me",
        headers=headers,
        json={
            "first_name": "Augusta",
            "last_name": "King",
            "gender": "female",
            "age": 29,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["first_name"] == "Augusta"
    assert updated.json()["age"] == 29

    changed = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "password123", "new_password": "newpassword456"},
    )
    assert changed.status_code == 200

    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "newpassword456"},
    )
    assert login_resp.status_code == 200


def test_user_chat_isolation() -> None:
    client = TestClient(create_app())
    token_a, _, _ = _signup(client, "usera@example.com", first_name="UserA")
    token_b, _, _ = _signup(client, "userb@example.com", first_name="UserB")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    created = client.post("/api/chats", headers=headers_a, json={"title": "Secret A"})
    assert created.status_code == 200
    chat_id = created.json()["chat_id"]

    # User B cannot see User A's chat in list or fetch it directly
    assert client.get("/api/chats", headers=headers_b).json() == []
    assert client.get(f"/api/chats/{chat_id}", headers=headers_b).status_code == 404
    assert (
        client.post(
            f"/api/chats/{chat_id}/messages",
            headers=headers_b,
            json={"content": "steal"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/chats/{chat_id}",
            headers=headers_b,
            json={"title": "Hacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/chats/{chat_id}", headers=headers_b).status_code == 404

    # User A can rename and delete their own chat
    renamed = client.patch(
        f"/api/chats/{chat_id}",
        headers=headers_a,
        json={"title": "Renamed A"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Renamed A"
    assert client.delete(f"/api/chats/{chat_id}", headers=headers_a).status_code == 200
    assert client.get("/api/chats", headers=headers_a).json() == []
