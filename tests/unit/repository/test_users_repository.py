from src.database.models import User
from src.repository.users import UserRepository
from src.utils.security import verify_password


def test_create_and_get_user_by_email(db_session):
    user = UserRepository.create(
        db_session,
        username="john",
        email="john@example.com",
        hashed_password="hashed",
        role="user",
    )

    found = UserRepository.get_by_email(db_session, "john@example.com")

    assert found is not None
    assert found.id == user.id
    assert found.email == "john@example.com"
    assert found.role == "user"


def test_update_password(db_session):
    user = User(username="kate", email="kate@example.com", hashed_password="old", role="user")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    UserRepository.update_password(db_session, user, "new_hash")
    updated = UserRepository.get_by_id(db_session, user.id)

    assert updated is not None
    assert updated.hashed_password == "new_hash"
