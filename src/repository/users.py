import logging

from sqlalchemy.orm import Session

from src.database.models import User

logger = logging.getLogger(__name__)


class UserRepository:
    """Repository for user persistence."""

    @staticmethod
    def get_by_email(db: Session, email: str) -> User | None:
        """Retrieve a user by email.
        
        Args:
            db: Database session
            email: Email address to search for
        
        Returns:
            User object if found, else None
        """
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def get_by_id(db: Session, user_id: int) -> User | None:
        """Retrieve a user by ID.
        
        Args:
            db: Database session
            user_id: ID of the user to retrieve
        
        Returns:
            User object if found, else None
        """
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def create(
        db: Session,
        username: str,
        email: str,
        hashed_password: str,
        role: str = "user",
    ) -> User:
        """Create a new user.
        
        Args:
            db: Database session
            username: Username for the new user
            email: Email address for the new user
            hashed_password: Hashed password for the new user
            role: Role for the new user
        
        Returns:
            The created User object
        """
        user = User(username=username, email=email, hashed_password=hashed_password, role=role)
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("Created user with email: %s", email)
        return user

    @staticmethod
    def mark_verified(db: Session, user: User) -> User:
        """Mark a user as verified.
        
        Args:
            db: Database session
            user: User object to mark as verified
        
        Returns:
            Updated User object
        """
        user.is_verified = True
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_avatar(db: Session, user: User, avatar_url: str) -> User:
        """Update the avatar URL for a user.
        
        Args:
            db: Database session
            user: User object to update
            avatar_url: New avatar URL
        
        Returns:
            Updated User object
        """
        user.avatar_url = avatar_url
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_password(db: Session, user: User, hashed_password: str) -> User:
        """Update user's hashed password."""
        user.hashed_password = hashed_password
        db.commit()
        db.refresh(user)
        return user