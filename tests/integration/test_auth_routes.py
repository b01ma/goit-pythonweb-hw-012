from src.repository.users import UserRepository
from src.utils.security import create_email_token, create_password_reset_token, verify_password


def test_register_and_login(client):
    register_payload = {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "secret123",
    }
    reg_response = client.post("/api/auth/register", json=register_payload)
    assert reg_response.status_code == 201

    login_payload = {"email": "newuser@example.com", "password": "secret123"}
    login_response = client.post("/api/auth/login", json=login_payload)
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_login_form_urlencoded(client):
    register_payload = {
        "username": "formuser",
        "email": "formuser@example.com",
        "password": "secret123",
    }
    client.post("/api/auth/register", json=register_payload)

    response = client.post(
        "/api/auth/login",
        data={"username": "formuser@example.com", "password": "secret123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_forgot_password_returns_generic_message(client):
    response = client.post("/api/auth/forgot-password", json={"email": "noone@example.com"})
    assert response.status_code == 200
    assert response.json()["message"] == "If the email exists, a reset link has been sent"


def test_verify_email_and_request_email(client, db_session):
    user = UserRepository.create(
        db_session,
        username="verifyme",
        email="verifyme@example.com",
        hashed_password="hash",
        role="user",
    )

    request_email_response = client.post(
        "/api/auth/request-email",
        json={"email": user.email},
    )
    assert request_email_response.status_code == 200

    token = create_email_token(user.email)
    verify_response = client.get(f"/api/auth/verify-email?token={token}")
    assert verify_response.status_code == 200


def test_reset_password_success(client, db_session):
    user = UserRepository.create(
        db_session,
        username="resetme",
        email="resetme@example.com",
        hashed_password="old_hash",
        role="user",
    )
    token = create_password_reset_token(user.email)

    response = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "new_secret123"},
    )

    assert response.status_code == 200
    db_session.refresh(user)
    assert verify_password("new_secret123", user.hashed_password)
