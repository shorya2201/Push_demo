"""
Authentication Router.

This module handles all authentication-related operations including:
- User registration and login (OAuth2).
- Token management (generation and refreshing).
- Password management (forgot, reset, and change password).
- User session retrieval (/me).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.auth_service import AuthService
from app.dependencies import get_current_user, oauth2_scheme
from app.models.user import User
from app.utils import security
from app.models import user as user_model

# --- Schema Imports ---
from app.schemas.user import UserCreate, UserResponse
from app.schemas import auth as auth_schema

router = APIRouter(prefix="/auth", tags=["Authentication"])


# --- Routes ---


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user account.

    Creates a new user in the database. The user is inactive by default (if email verification
    is enforced) or active immediately depending on configuration.

    Args:
        user (UserCreate): The Pydantic model containing registration details (email, password, etc.).
        db (Session): The database session dependency.

    Returns:
        UserResponse: The newly created user's profile information (excluding the password hash).

    Raises:
        HTTPException: If the email address is already registered (400).
    """
    return AuthService.register_user(db, user)


@router.post("/login", response_model=auth_schema.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    Authenticate a user and return access tokens.

    Validates the user's credentials using the OAuth2 password flow. If successful,
    returns a JWT access token and a refresh token.

    Args:
        form_data (OAuth2PasswordRequestForm): Standard form data containing 'username' (email) and 'password'.
        db (Session): The database session dependency.

    Returns:
        Token: A Pydantic model containing `access_token`, `refresh_token`, and `token_type`.

    Raises:
        HTTPException: If authentication fails due to incorrect email or password (401).
    """
    user = AuthService.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    return AuthService.create_tokens(user)


@router.post("/logout", response_model=auth_schema.LogoutResponse)
def logout(token: str = Depends(oauth2_scheme)):
    """
    Logout the current user.

    Invalidates the provided access token. In a stateless JWT system, this usually involves
    adding the token to a deny-list (blacklist) or simply clearing the client-side session.

    Args:
        token (str): The current OAuth2 access token.

    Returns:
        LogoutResponse: A specific success message model for logout actions.
    """
    AuthService.logout(token)
    return auth_schema.LogoutResponse(message="Successfully logged out")


@router.post("/forgot-password", response_model=auth_schema.ForgotPasswordResponse)
def forgot_password(
    request: auth_schema.ForgotPasswordRequest, db: Session = Depends(get_db)
):
    """
    Initiate the password reset process.

    Receives an email address. If the email exists in the system, a reset link/token
    is sent to that address. If the email does not exist, a generic success message
    is still returned to prevent email enumeration attacks.

    Args:
        request (ForgotPasswordRequest): Schema containing the user's email address.
        db (Session): The database session dependency.

    Returns:
        ForgotPasswordResponse: A message confirming that instructions have been sent.
    """
    AuthService.request_password_reset(db, request.email)
    return auth_schema.ForgotPasswordResponse(
        message="Reset instructions sent if email exists"
    )


@router.post("/reset-password", response_model=auth_schema.ResetPasswordResponse)
def reset_password(
    request: auth_schema.ResetPasswordRequest, db: Session = Depends(get_db)
):
    """
    Reset the user's password using a verification token.

    Verifies the validity and expiration of the reset token. If valid, updates
    the user's password to the new value provided.

    Args:
        request (ResetPasswordRequest): Schema containing the valid token and the new password.
        db (Session): The database session dependency.

    Returns:
        ResetPasswordResponse: A success model confirming the password update.

    Raises:
        HTTPException: If the token is invalid or expired (400).
    """
    AuthService.reset_password(db, request.token, request.new_password)
    return auth_schema.ResetPasswordResponse(
        message="Password has been reset successfully", success=True
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Get the current user's profile.

    Retrieves the details of the currently authenticated user based on the access token provided in the header.

    Args:
        current_user (User): The user object injected by the `get_current_user` dependency.

    Returns:
        UserResponse: The authenticated user's profile data.
    """
    return current_user


@router.post("/refresh-token", response_model=auth_schema.Token)
def refresh_token(
    request: auth_schema.RefreshTokenRequest, db: Session = Depends(get_db)
):
    """
    Refresh an expired access token.

    Accepts a valid refresh token and issues a new pair of access/refresh tokens.
    This endpoint allows the user to maintain a session without re-entering credentials.

    Args:
        request (RefreshTokenRequest): Schema containing the refresh token.
        db (Session): The database session dependency.

    Returns:
        Token: A new set of JWT tokens.

    Raises:
        HTTPException: If the refresh token is invalid, expired, or the user no longer exists (401).
    """
    try:
        # 1. Verify the refresh token
        payload = security.verify_token(request.refresh_token)

        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
            )

        # 2. Safely extract the email
        email = None
        if isinstance(payload, dict):
            email = payload.get("sub")
        elif hasattr(payload, "sub"):
            email = payload.sub

        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: No email (sub) found",
            )

        # 3. Check if user exists
        user = db.query(user_model.User).filter(user_model.User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
            )

        # 4. Create NEW tokens
        return AuthService.create_tokens(user)

    except HTTPException as he:
        raise he
    except Exception as e:
        # Internal logging can be added here
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not refresh token"
        ) from e


@router.post("/change-password", response_model=auth_schema.ChangePasswordResponse)
def change_password(
    request: auth_schema.ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Change the authenticated user's password.

    Requires the user to provide their current password for security verification
    before setting the new password.

    Args:
        request (ChangePasswordRequest): Schema containing `current_password` and `new_password`.
        db (Session): The database session dependency.
        current_user (User): The currently authenticated user.

    Returns:
        ChangePasswordResponse: A success model confirming the change.

    Raises:
        HTTPException: If the `current_password` does not match the stored hash (403).
    """
    # 1. Verify old password
    if not security.verify_password(
        request.current_password, current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Invalid current password"
        )

    # 2. Hash new password
    new_hashed_password = security.get_password_hash(request.new_password)

    # 3. Update DB
    current_user.password_hash = new_hashed_password
    db.commit()

    return auth_schema.ChangePasswordResponse(
        message="Password updated successfully", success=True
    )
