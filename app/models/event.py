"""
Event Database Models.

This module defines the SQLAlchemy models and enumerations for the event management system.
It includes:
- EventStatus: Lifecycle states for an event.
- EventVisibility: Scopes for who can view the event.
- Event: The central database table for storing event details.

"""

import uuid
import enum
from sqlalchemy import (
    Column,
    String,
    Integer,
    Text,
    TIMESTAMP,
    ForeignKey,
    Enum,
    Boolean,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class EventStatus(str, enum.Enum):
    """
    Enumeration of possible event life-cycle states.

    Attributes:
        DRAFT: Event is created but not visible to users.
        PUBLISHED: Event is live and accepting RSVPs.
        COMPLETED: Event has occurred.
        CANCELLED: Event was called off.
        ARCHIVED: Event is hidden from active lists but preserved.
    """

    DRAFT = "draft"
    PUBLISHED = "published"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ARCHIVED = "archived"


class EventVisibility(str, enum.Enum):
    """
    Enumeration for event audience targeting and visibility scopes.

    Attributes:
        ALL: Visible to the entire organization.
        DEPARTMENT: Visible only to the creator's department.
        CUSTOM: Visible only to specific invited users.
    """

    ALL = "all"
    DEPARTMENT = "department"
    CUSTOM = "custom"


class Event(Base):
    """
    Database model representing an organizational event.

    This table stores all logistical and display details for an event, including
    time, location, capacity, and visibility rules. It supports soft-deletion
    via the `deleted_at` column.

    Attributes:
        id (str): Primary Key UUID.
        title (str): Headline title of the event.
        description (str): Detailed text description.
        location (str): Physical or virtual location.
        event_date (datetime): Start date and time.
        event_end_date (datetime): End date and time.
        max_capacity (int): Maximum number of attendees (null for unlimited).
        rsvp_deadline (datetime): Date after which responses are closed.
        status (EventStatus): Current lifecycle state (default: DRAFT).
        visibility_type (EventVisibility): Audience scope (default: ALL).
        allow_response_editing (bool): If True, users can change their RSVP status.
        created_by_user_id (str): ID of the user creating the event.
        created_at (datetime): Timestamp of creation.
        updated_at (datetime): Timestamp of last update.
        deleted_at (datetime): Timestamp of soft deletion (null if active).
    """

    __tablename__ = "events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    location = Column(String(255), nullable=True)
    event_date = Column(TIMESTAMP, nullable=False)
    event_end_date = Column(TIMESTAMP, nullable=True)
    max_capacity = Column(Integer, nullable=True)
    rsvp_deadline = Column(TIMESTAMP, nullable=True)

    status = Column(Enum(EventStatus), default=EventStatus.DRAFT)
    visibility_type = Column(Enum(EventVisibility), default=EventVisibility.ALL)
    allow_response_editing = Column(Boolean, default=True)

    created_by_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    created_at = Column(
        TIMESTAMP, server_default=func.now()
    )  # pylint: disable=not-callable
    updated_at = Column(
        TIMESTAMP, server_default=func.now(), onupdate=func.now()
    )  # pylint: disable=not-callable
    deleted_at = Column(
        TIMESTAMP, nullable=True
    )  # Soft delete for "Suspend/Delete" task

    # Relationships
    responses = relationship("EventResponse", back_populates="event")
    email_logs = relationship("EmailLog", back_populates="event")
