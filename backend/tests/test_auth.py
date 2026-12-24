"""Unit and API integration tests for user authentication endpoints."""

from app.core.security import create_password_reset_token


def test_register_user_success(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Alice Developer", "email": "alice@example.com", "password": "SecurePassword123!"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Alice Developer"
    assert data["email"] == "alice@example.com"
    assert data["role"] == "consumer"
    assert "id" in data


def test_register_ignores_client_role(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Mallory Test",
            "email": "mallory@example.com",
            "password": "SecurePassword123!",
            "role": "admin",
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == "consumer"


def test_login_user_success(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "Bob Developer", "email": "bob@example.com", "password": "SecurePassword123!"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "SecurePassword123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "bob@example.com"


def test_forgot_password_does_not_leak_reset_token(client):
    client.post(
        "/api/v1/auth/register",
        json={"name": "Charlie Test", "email": "charlie@example.com", "password": "OriginalPassword123!"},
    )
    forgot_res = client.post("/api/v1/auth/forgot-password", json={"email": "charlie@example.com"})
    assert forgot_res.status_code == 200
    assert "reset_token" not in forgot_res.json()

    # Non-existent email returns the exact same generic message.
    missing_res = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert missing_res.status_code == 200
    assert missing_res.json() == forgot_res.json()


def test_reset_password_requires_password_reset_token_type(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Dana Test", "email": "dana@example.com", "password": "OriginalPassword123!"},
    )
    user = reg.json()
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "dana@example.com", "password": "OriginalPassword123!"},
    )
    access_token = login_res.json()["access_token"]
    refresh_token = login_res.json()["refresh_token"]

    # Regular access tokens cannot reset passwords.
    bad_reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": access_token, "new_password": "NewPassword123!"},
    )
    assert bad_reset.status_code == 400

    # Dedicated password_reset token succeeds and revokes old refresh tokens.
    reset_token = create_password_reset_token(subject=user["id"], role=user["role"])
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword123!"},
    )
    assert reset_res.status_code == 204

    old_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert old_refresh.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "dana@example.com", "password": "NewPassword123!"},
    )
    assert new_login.status_code == 200


def test_google_login_rejects_unverified_login(client):
    raw_email = client.post(
        "/api/v1/auth/google",
        json={"email": "victim@example.com", "name": "Attacker"},
    )
    assert raw_email.status_code == 422

    unverified = client.post(
        "/api/v1/auth/google",
        json={"credential": "fake.unsigned.token"},
    )
    assert unverified.status_code == 501

