from datetime import date, timedelta

from src.database.models import User
from src.utils.security import create_access_token, get_password_hash


def _auth_headers(email: str) -> dict[str, str]:
    token = create_access_token({"sub": email})
    return {"Authorization": f"Bearer {token}"}


def test_contacts_crud_and_queries(client, db_session):
    user = User(
        username="contacts_owner",
        email="contacts_owner@example.com",
        hashed_password=get_password_hash("secret123"),
        role="user",
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    headers = _auth_headers(user.email)

    birthday_soon = (date.today() + timedelta(days=2)).isoformat()
    create_payload = {
        "first_name": "Jane",
        "last_name": "Doe",
        "email": "jane.contacts@example.com",
        "phone": "5551112233",
        "birthday": birthday_soon,
        "additional_data": "friend",
    }
    create_response = client.post("/api/contacts", json=create_payload, headers=headers)
    assert create_response.status_code == 201
    contact_id = create_response.json()["id"]

    get_response = client.get(f"/api/contacts/{contact_id}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["email"] == "jane.contacts@example.com"

    list_response = client.get("/api/contacts?skip=0&limit=10", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    search_response = client.get("/api/contacts?first_name=Jan", headers=headers)
    assert search_response.status_code == 200
    assert search_response.json()["total"] == 1

    birthdays_response = client.get("/api/contacts/upcoming-birthdays?days=7", headers=headers)
    assert birthdays_response.status_code == 200
    assert birthdays_response.json()["total"] >= 1

    update_response = client.put(
        f"/api/contacts/{contact_id}",
        json={"additional_data": "best friend"},
        headers=headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["additional_data"] == "best friend"

    delete_response = client.delete(f"/api/contacts/{contact_id}", headers=headers)
    assert delete_response.status_code == 204
