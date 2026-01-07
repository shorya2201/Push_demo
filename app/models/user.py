"""
User and Organization Database Models.

This module defines the SQLAlchemy models for the core user management system.
It includes:
- User Roles: Enumeration for access control.
- Departments: Organizational units.
- Users: The main authentication and profile entity.
- Password Reset Tokens: Security tokens for account recovery.
- Audit Logs: System-wide activity tracking.
"""

import uuid
import enum
from sqlalchemy import Column, String, Boolean, TIMESTAMP, ForeignKey, Enum, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


# Enums
class UserRole(str, enum.Enum):
    """
    Enumeration of user roles for permission management.

    Attributes:
        HR: Human Resources access level.
        EMPLOYEE: Standard user access level.
        ADMIN: Full system administrator access level.
    """

    HR = "hr"
    EMPLOYEE = "employee"
    ADMIN = "admin"


# 1. Departments Table (Required for User FK and Admin Stats)
class Department(Base):
    """
    Database model representing an organizational department.

    Departments are used to group users and can be used for targeted event visibility.

    Attributes:
        id (str): Primary Key UUID.
        name (str): The display name of the department.
        description (str): Optional details about the department.
        created_at (datetime): Timestamp of creation.
    """

    __tablename__ = "departments"  #

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationships
    users = relationship("User", back_populates="department")


# 2. Users Table (Core Auth)
class User(Base):
    """
    Database model representing a system user.

    This table stores authentication credentials, profile information, and
    access control roles. It links users to departments and tracks their activity.

    Attributes:
        id (str): Primary Key UUID.
        email (str): Unique email address used for login.
        password_hash (str): Bcrypt hashed password.
        first_name (str): User's given name.
        last_name (str): User's family name.
        role (UserRole): Access level (HR, EMPLOYEE, or ADMIN).
        department_id (str): Foreign key linking to the Department model.
        is_active (bool): Flag to enable or disable login access.
        created_at (datetime): Timestamp of account creation.
        updated_at (datetime): Timestamp of last profile update.
    """

    __tablename__ = "users"  #

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.EMPLOYEE, nullable=False)
    department_id = Column(String(36), ForeignKey("departments.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    department = relationship("Department", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user")


# 3. Password Reset Tokens (For Forgot Password Flow)
class PasswordResetToken(Base):
    """
    Database model for storing secure password reset tokens.

    These tokens are generated when a user requests a password reset and
    are invalidated after use or expiration.

    Attributes:
        id (str): Primary Key UUID.
        user_id (str): Foreign key linking to the User requesting the reset.
        token (str): The unique secure token string.
        expires_at (datetime): The expiration timestamp for the token.
        used (bool): Flag indicating if the token has already been consumed.
        created_at (datetime): Timestamp of token generation.
    """

    __tablename__ = "password_reset_tokens"  #

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    token = Column(String(255), unique=True, nullable=False)
    expires_at = Column(TIMESTAMP, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())


class AuditLog(Base):
    """
    Database model for tracking system usage and administrative actions.

    This table serves as an immutable history of critical actions taken within
    the system, such as deleting events or modifying user accounts.

    Attributes:
        id (str): Primary Key UUID.
        user_id (str): The user who performed the action (optional).
        event_id (str): The event related to the action (optional).
        action (str): A string descriptor of the action (e.g., "DELETE_EVENT").
        changes (dict): JSON payload storing the 'before' and 'after' state.
        ip_address (str): The IP address of the client performing the action.
        created_at (datetime): Timestamp when the action occurred.
    """

    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)

    # NOTE: Ensure 'events' table exists in app/models/event.py
    event_id = Column(String(36), ForeignKey("events.id"), nullable=True)

    action = Column(String(50), nullable=False)
    changes = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationship back to User
    user = relationship("User", back_populates="audit_logs")
