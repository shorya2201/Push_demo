from datetime import datetime, timedelta
import uuid
import redis
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.config import settings
from app.models.user import User, PasswordResetToken
from app.schemas.user import UserCreate
from app.utils.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
)

redis_client = redis.Redis(
    host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True
)


class AuthService:
    """
    Service layer handling core authentication and user identity management.

    This class encapsulates logic for registration, login/logout flows,
    token generation, and password recovery.
    """

    @staticmethod
    def register_user(db: Session, user: UserCreate) -> User:
        """
        Registers a new user in the system.

        Performs a check for existing emails, hashes the raw password,
        and initializes the user account.

        Args:
            db (Session): The database session.
            user (UserCreate): The Pydantic schema containing registration data.

        Returns:
            User: The newly created ORM User object.

        Raises:
            HTTPException (400): If a user with the provided email already exists.
        """
        if db.query(User).filter(User.email == user.email).first():
            raise HTTPException(status_code=400, detail="Email exists")

        hashed_password = get_password_hash(user.password)
        db_user = User(
            email=user.email,
            password_hash=hashed_password,
            first_name=user.first_name,
            last_name=user.last_name,
            role=user.role,
            department_id=user.department_id,
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> User | None:
        """
        Verifies user credentials and account status.

        Checks if the user exists, if the password matches the stored hash,
        and if the account is currently marked as active.

        Args:
            db (Session): The database session.
            email (str): The user's email address.
            password (str): The raw password string.

        Returns:
            User | None: The User object if authentication succeeds,
                         otherwise None.
        """
        user = db.query(User).filter(User.email == email).first()
        if not user or not verify_password(password, user.password_hash):
            return None
        if not user.is_active:
            return None
        return user

    @staticmethod
    def create_tokens(user: User) -> dict:
        """
        Generates an OAuth2 token pair for a validated user.

        Args:
            user (User): The authenticated user object.

        Returns:
            dict: A dictionary containing:
                - access_token (str): JWT for API access (includes role claims).
                - refresh_token (str): Token for refreshing the session.
                - token_type (str): Fixed as "bearer".
        """
        return {
            "access_token": create_access_token(
                {"sub": user.email, "role": user.role.value}
            ),
            "refresh_token": create_refresh_token({"sub": user.email}),
            "token_type": "bearer",
        }

    @staticmethod
    def logout(token: str) -> None:
        """
        Invalidates a specific access token.

        Adds the JTI (JWT ID) to a blacklist (typically Redis or DB)
        to prevent further usage until expiry.

        Args:
            token (str): The encoded JWT access token string.
        """
        redis_key = f"blacklist:{token}"

        # Save to Redis with an expiration time
        # We use the ACCESS_TOKEN_EXPIRE_MINUTES from settings
        expiry_seconds = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

        redis_client.setex(redis_key, expiry_seconds, "true")

        return {"message": "Successfully logged out"}

    @staticmethod
    def request_password_reset(db: Session, email: str) -> dict:
        """
        Initiates the password reset flow.

        If the user exists, generates a unique token and simulates sending an email.
        Always returns a generic success message to prevent email enumeration attacks.

        Args:
            db (Session): The database session.
            email (str): The email provided by the user.

        Returns:
            dict: A generic message indicating instructions were sent.
        """
        user = db.query(User).filter(User.email == email).first()
        if user:
            token = str(uuid.uuid4())
            reset_entry = PasswordResetToken(
                user_id=user.id,
                token=token,
                expires_at=datetime.now() + timedelta(hours=1),
            )
            db.add(reset_entry)
            db.commit()
            print(f"MOCK EMAIL: Reset link http://localhost:8000/reset?token={token}")
        return {"message": "Reset instructions sent if email exists"}

    @staticmethod
    def reset_password(db: Session, token: str, new_password: str) -> dict:
        """
        Completes the password reset process.

        Validates the reset token (existence, expiration, and usage status)
        before updating the user's password.

        Args:
            db (Session): The database session.
            token (str): The UUID string received via email.
            new_password (str): The new raw password to set.

        Returns:
            dict: A success message.

        Raises:
            HTTPException (400): If the token is invalid, expired, or already used.
        """
        reset_token = (
            db.query(PasswordResetToken)
            .filter(PasswordResetToken.token == token, PasswordResetToken.used == False)
            .first()
        )
        if not reset_token or reset_token.expires_at < datetime.utcnow():
            raise HTTPException(status_code=400, detail="Invalid token")

        user = db.query(User).filter(User.id == reset_token.user_id).first()
        user.password_hash = get_password_hash(new_password)
        reset_token.used = True
        db.commit()
        return {"message": "Password reset success"}
