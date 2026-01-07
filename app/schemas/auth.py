"""
Authentication Schema Module.

This module defines Pydantic models for:
- Token generation and refreshing
- Password management (Forgot, Reset, Change)
- Authentication responses (Logout)
"""

from typing import Optional
from pydantic import BaseModel, EmailStr, Field

# --- Token Schemas ---


class Token(BaseModel):
    """
    Schema for the OAuth2 / JWT token response.
    """

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """
    Schema for payload data extracted from a decoded JWT.
    """

    email: Optional[str] = None
    role: Optional[str] = None
    user_id: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    """
    Request schema for the token rotation endpoint.
    """

    refresh_token: str = Field(
        ..., description="The valid refresh token previously issued to the client"
    )


# --- Password & Account Action Schemas ---


class LogoutResponse(BaseModel):
    """
    Response schema for user logout.
    """

    message: str = Field(..., example="Successfully logged out")


class ForgotPasswordRequest(BaseModel):
    """
    Request schema for initiating a password reset.
    """

    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    """
    Response schema for forgot password request.
    """

    message: str = Field(..., example="Reset instructions sent if email exists")


class ResetPasswordRequest(BaseModel):
    """
    Request schema for resetting the password using a token.
    """

    token: str
    new_password: str = Field(
        ..., min_length=8, description="The desired new password (min 8 chars)"
    )


class ResetPasswordResponse(BaseModel):
    """
    Response schema for successful password reset.
    """

    message: str = Field(..., example="Password has been reset successfully")
    success: bool = Field(True, example=True)


class ChangePasswordRequest(BaseModel):
    """
    Request schema for updating a logged-in user's password.
    """

    current_password: str = Field(
        ..., min_length=1, description="The user's existing password"
    )
    new_password: str = Field(
        ..., min_length=8, description="The desired new password (min 8 chars)"
    )


class ChangePasswordResponse(BaseModel):
    """
    Response schema for successful password change.
    """

    message: str = Field(..., example="Password updated successfully")
    success: bool = Field(True, example=True)
