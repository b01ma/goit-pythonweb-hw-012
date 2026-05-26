import json
from datetime import datetime

from fastapi import BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from src.database.db import get_db
from src.database.models import User
from src.exceptions import AuthenticationError, ConflictError, EmailVerificationError
from src.repository.users import UserRepository
from src.schemas import TokenResponse, UserCreate
from src.services.email import send_password_reset_email, send_verification_email
from src.utils.redis_client import redis_client
from src.utils.security import (
    create_access_token,
    create_email_token,
    create_password_reset_token,
    decode_token,
    get_email_from_reset_token,
    get_email_from_token,
    get_password_hash,
    verify_password,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


class AuthService:
    """Service for authentication flows."""

    @staticmethod
    def register_user(
        db: Session, user_data: UserCreate, background_tasks: BackgroundTasks
    ) -> User:
        """Register a new user and send verification email.
        
        Args:
            db: Database session
            user_data: User creation data
            background_tasks: FastAPI background tasks for sending email
        
        Returns:
            Created User object
        
        Raises:
            ConflictError: If user with email already exists
        """
        existing_user = UserRepository.get_by_email(db, user_data.email)
        if existing_user:
            raise ConflictError(f"User with email '{user_data.email}' already exists.")

        user = UserRepository.create(
            db,
            username=user_data.username,
            email=user_data.email,
            hashed_password=get_password_hash(user_data.password),
            role="user",
        )
        token = create_email_token(user.email)
        background_tasks.add_task(send_verification_email, user.email, user.username, token)
        return user

    @staticmethod
    def login_user(db: Session, email: str, password: str) -> TokenResponse:
        """Authenticate user and return access token.
        
        Args:
            db: Database session
            email: User email
            password: User password
        
        Returns:
            TokenResponse with access token
        
        Raises:
            AuthenticationError: If credentials are invalid
        """
        user = UserRepository.get_by_email(db, email)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password.")

        # Cache user info in Redis on successful login.
        user_data = {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "role": user.role,
            "is_verified": user.is_verified,
            "avatar_url": user.avatar_url,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
        try:
            redis_client.set(f"user:{user.email}", json.dumps(user_data), ex=3600)
        except Exception:
            pass

        return TokenResponse(access_token=create_access_token({"sub": user.email}))

    @staticmethod
    def verify_email(db: Session, token: str) -> User:
        """Verify user email using a token.
        
        Args:
            db: Database session
            token: Email verification token
        
        Returns:
            Verified User object
        
        Raises:
            EmailVerificationError: If token is invalid or expired
            AuthenticationError: If user not found
        """
        try:
            email = get_email_from_token(token)
        except JWTError as exc:
            raise EmailVerificationError("Invalid or expired verification token.") from exc

        user = UserRepository.get_by_email(db, email)
        if not user:
            raise AuthenticationError("User not found.")
        if user.is_verified:
            return user

        return UserRepository.mark_verified(db, user)

    @staticmethod
    def request_verification_email(
        db: Session, email: str, background_tasks: BackgroundTasks
    ) -> None:
        """Request a new verification email for a user.
        
        Args:
            db: Database session
            email: User email
            background_tasks: FastAPI background tasks for sending email
        
        Raises:
            AuthenticationError: If user not found
        """
        user = UserRepository.get_by_email(db, email)
        if not user:
            raise AuthenticationError("User not found.")
        if user.is_verified:
            return

        token = create_email_token(user.email)
        background_tasks.add_task(send_verification_email, user.email, user.username, token)

    @staticmethod
    def request_password_reset(
        db: Session, email: str, background_tasks: BackgroundTasks
    ) -> None:
        """Request password reset email for user if account exists.

        Args:
            db: Database session
            email: User email
            background_tasks: FastAPI background tasks for sending email
        """
        user = UserRepository.get_by_email(db, email)
        if not user:
            return

        token = create_password_reset_token(user.email)
        background_tasks.add_task(send_password_reset_email, user.email, user.username, token)

    @staticmethod
    def reset_password(db: Session, token: str, new_password: str) -> None:
        """Reset user password using reset token.

        Args:
            db: Database session
            token: Password reset token
            new_password: New plain-text password

        Raises:
            EmailVerificationError: If token is invalid or expired
            AuthenticationError: If user not found
        """
        try:
            email = get_email_from_reset_token(token)
        except JWTError as exc:
            raise EmailVerificationError("Invalid or expired password reset token.") from exc

        user = UserRepository.get_by_email(db, email)
        if not user:
            raise AuthenticationError("User not found.")

        UserRepository.update_password(db, user, get_password_hash(new_password))

        # Invalidate cache after password reset.
        try:
            redis_client.delete(f"user:{email}")
        except Exception:
            pass


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("scope") != "access_token":
            raise credentials_exception
        email = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc

    cached = None
    try:
        cached = redis_client.get(f"user:{email}")
    except Exception:
        cached = None

    if cached:
        raw_cached = cached.decode() if isinstance(cached, (bytes, bytearray)) else str(cached)
        user_data = json.loads(raw_cached)
        created_at = user_data.get("created_at")
        parsed_created_at = (
            datetime.fromisoformat(created_at) if isinstance(created_at, str) and created_at else None
        )
        user = User(
            id=user_data["id"],
            email=user_data["email"],
            username=user_data["username"],
            role=user_data.get("role", "user"),
            is_verified=user_data.get("is_verified", False),
            avatar_url=user_data.get("avatar_url"),
            created_at=parsed_created_at,
        )
        return user

    # Fallback to DB if not cached
    user = UserRepository.get_by_email(db, email)
    if user is None:
        raise credentials_exception

    user_data = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "role": user.role,
        "is_verified": user.is_verified,
        "avatar_url": user.avatar_url,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    try:
        redis_client.set(f"user:{user.email}", json.dumps(user_data), ex=3600)
    except Exception:
        pass

    return user