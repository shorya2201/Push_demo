"""
User Schema Module.

This module defines Pydantic models for User operations:
- User Creation (Registration)
- User Response (Public Profile)
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict

# from app.models.user import UserRole # Uncomment if using Enum for roles


# --- Base Schema (Shared properties) ---
class UserBase(BaseModel):
    """
    Base schema representing shared user properties.
    """

    email: EmailStr
    first_name: str
    last_name: str
    department_id: Optional[str] = None
    role: str = "employee"


# --- Create Schema (Password required) ---
class UserCreate(UserBase):
    """
    Input schema for user registration.
    """

    password: str


# --- Response Schema (Return data to client) ---
class UserResponse(UserBase):
    """
    Public-facing output schema for User data.
    Used by /auth/me and /admin/users.
    """

    id: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    # Pydantic V2 Configuration
    model_config = ConfigDict(from_attributes=True)
