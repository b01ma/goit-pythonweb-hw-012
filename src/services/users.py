from sqlalchemy.orm import Session

from src.database.models import User
from src.exceptions import AuthenticationError, AuthorizationError
from src.repository.users import UserRepository
from src.utils.cloudinary import upload_avatar


class UserService:
    """Service for current-user operations."""

    @staticmethod
    def update_avatar(db: Session, user: User, file) -> User:
        """Update the avatar for a user.
        
        Args:
            db: Database session
            user: User object
            file: File object for the new avatar
        
        Returns:
            Updated User object

        Raises:
            AuthenticationError: If user not found
            AuthorizationError: If user role is not admin
        """
        if getattr(user, "role", "user") != "admin":
            raise AuthorizationError("Only admin users can update avatar.")

        db_user = UserRepository.get_by_id(db, user.id)
        if not db_user:
            raise AuthenticationError("User not found.")

        avatar_url = upload_avatar(file, f"user_{user.id}")
        updated_user = UserRepository.update_avatar(db, db_user, avatar_url)
        # Admin action logging
        if getattr(user, "role", None) == "admin":
            from src.utils.admin_logging import log_admin_action
            log_admin_action(user.id, "change_avatar", f"Changed avatar to {avatar_url}")
        return updated_user