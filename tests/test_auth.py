
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.models.user import User


# 1. Test successful user registration
def test_user_registration(client, db_session):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "pytest@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "pytest@example.com"
    assert data["is_active"] is True
    assert "password_hash" not in data

    # Verify user exists in test database
    user = db_session.query(User).filter(
        User.email == "pytest@example.com"
    ).first()

    assert user is not None
    assert user.password_hash != "TestPassword123"


# 2. Test duplicate registration
def test_duplicate_registration(client):
    user_data = {
        "email": "duplicate@example.com",
        "password": "TestPassword123"
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Email is already registered"


# 3. Test successful login
def test_successful_login(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


# 4. Test incorrect password
def test_login_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrongpass@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


# 5. Test protected endpoint with valid JWT
def test_get_current_user(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "TestPassword123"
        }
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "profile@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"


# 6. Test protected endpoint without token
def test_get_current_user_without_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


# 7. Test invalid JWT token
def test_get_current_user_with_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid-token-123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


# 8. Test expired JWT token
def test_get_current_user_with_expired_token(client):
    expired_token = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"

def create_logged_in_user(client, email):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    return response.json()


def test_refresh_token_rotation(client):
    tokens = create_logged_in_user(client, "refresh@example.com")

    old_refresh_token = tokens["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token}
    )

    assert response.status_code == 200

    new_tokens = response.json()

    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]
    assert new_tokens["refresh_token"] != old_refresh_token

    # Old refresh token must no longer work.
    old_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token}
    )

    assert old_response.status_code == 401


def test_refresh_with_invalid_token(client):
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid-token"}
    )

    assert response.status_code == 401


def test_logout_revokes_refresh_token(client):
    tokens = create_logged_in_user(client, "logout@example.com")

    refresh_token = tokens["refresh_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token}
    )

    assert logout_response.status_code == 200

    # Revoked refresh token cannot be reused.
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )

    assert refresh_response.status_code == 401
