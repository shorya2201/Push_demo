"""
Database Models Registry.

This module imports the SQLAlchemy `Base` and all application model classes.
Importing models here ensures they are registered with `Base.metadata`.
This is primarily used by Alembic for autogenerating migrations and by
the application initialization to ensure all tables are properly recognized.
"""

# Import Base to access metadata
# (Registers all models)
from app.database import Base

# Import all models so they are registered with Base.metadata
from app.models.user import User, Department, PasswordResetToken, AuditLog
from app.models.event import Event
from app.models.response import EventResponse
from app.models.email import EmailTemplate, EmailLog
