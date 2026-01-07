"""
Authentication and Authorization Dependencies.

This module defines FastAPI dependencies used to secure API endpoints.
It handles:
1. extracting and validating JWT access tokens.
2. Checking if tokens have been blacklisted (logged out).
3. Retrieving the current authenticated user from the database.
4. Enforcing Role-Based Access Control (RBAC).
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from app.database import get_db
from app.config import settings
from app.services.auth_service import redis_client
from app.models.user import User
from app.schemas.auth import TokenData

# from app.utils.security import is_token_blacklisted

# Defines the source of the token (Authorization header: Bearer <token>)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def is_token_blacklisted(token: str) -> bool:
    """
    Checks Redis to see if the token has been logged out.
    Returns True if the token is found in the blacklist.
    """
    # We check if the key "blacklist:{token}" exists in Redis
    return redis_client.exists(f"blacklist:{token}") > 0


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    """
    Validates the access token and retrieves the current user.

    This dependency performs several security checks:
    1. Checks if the token is in the blacklist (Logout enforcement).
    2. Decodes and verifies the JWT signature.
    3. Extracts user identity (email) from the token payload.
    4. Fetches the user object from the database.

    Args:
        token (str): The JWT access token extracted from the Authorization header.
        db (Session): The active database session.

    Raises:
        HTTPException (401): If the token is blacklisted, expired, invalid,
                             or if the user does not exist.

    Returns:
        User: The authenticated SQLAlchemy User object.
    """
    # 1. Check Blacklist (Logout Feature)
    if is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="You are currently logged out",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Validate JWT
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        email: str = payload.get("sub")
        role: str = payload.get("role")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email, role=role)
    except JWTError as exc:
        raise credentials_exception from exc

    user = db.query(User).filter(User.email == token_data.email).first()
    if user is None:
        raise credentials_exception
    return user


def require_role(allowed_roles: list[str]):
    """
    Factory function for Role-Based Access Control (RBAC).

    Creates a dependency that checks if the authenticated user has one of the
    required roles.

    Args:
        allowed_roles (list[str]): A list of role strings (e.g., ["admin", "hr"]).

    Returns:
        Callable: A dependency function that returns the user if authorized
                  or raises 403 Forbidden.
    """

    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Operation not permitted"
            )
        return current_user

    return role_checker


def get_current_active_admin(current_user: User = Depends(get_current_user)):
    """
    Dependency to restrict access strictly to Administrators.

    This is a specialized version of `require_role` specifically for Admin-only endpoints.

    Args:
        current_user (User): The authenticated user (injected by `get_current_user`).

    Raises:
        HTTPException (403): If the user's role is not 'admin'.

    Returns:
        User: The authenticated admin user.
    """
    # Check if the role is 'admin'.
    # Note: If you used an Enum for roles, use: if current_user.role.value != "admin":
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions"
        )
    return current_user
