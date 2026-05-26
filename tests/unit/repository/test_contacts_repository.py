from datetime import date

from src.database.models import User
from src.repository.contacts import ContactRepository
from src.schemas import ContactCreate


def test_create_and_get_contact(db_session):
    user = User(username="owner", email="owner@example.com", hashed_password="hash", role="user")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    payload = ContactCreate(
        first_name="Ann",
        last_name="Smith",
        email="ann@example.com",
        phone="1234567890",
        birthday=date(2000, 1, 1),
        additional_data="note",
    )

    created = ContactRepository.create(db_session, payload, user.id)
    fetched = ContactRepository.get_by_id(db_session, created.id, user.id)

    assert fetched.id == created.id
    assert fetched.email == "ann@example.com"


def test_delete_contact(db_session):
    user = User(username="owner2", email="owner2@example.com", hashed_password="hash", role="user")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    payload = ContactCreate(
        first_name="Tom",
        last_name="Lane",
        email="tom@example.com",
        phone="1234567899",
        birthday=date(1999, 12, 31),
        additional_data=None,
    )

    created = ContactRepository.create(db_session, payload, user.id)
    ContactRepository.delete(db_session, created.id, user.id)

    contacts, total = ContactRepository.get_all(db_session, user.id)
    assert total == 0
    assert contacts == []
