from io import BytesIO

from src.database.models import User
from src.utils.security import create_access_token, get_password_hash


def test_non_admin_cannot_update_avatar(client, db_session):
    user = User(
        username="u1",
        email="u1@example.com",
        hashed_password=get_password_hash("secret123"),
        role="user",
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token({"sub": user.email})

    response = client.patch(
        "/api/users/avatar",
        files={"file": ("avatar.png", BytesIO(b"x"), "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_update_avatar(client, db_session, monkeypatch):
    admin = User(
        username="admin",
        email="admin@example.com",
        hashed_password=get_password_hash("secret123"),
        role="admin",
        is_verified=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    monkeypatch.setattr("src.services.users.upload_avatar", lambda file, public_id: "http://cdn/avatar")

    token = create_access_token({"sub": admin.email})

    response = client.patch(
        "/api/users/avatar",
        files={"file": ("avatar.png", BytesIO(b"x"), "image/png")},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["avatar_url"] == "http://cdn/avatar"
