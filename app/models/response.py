"""
Event Response Database Models.

This module defines the SQLAlchemy models for tracking user RSVPs and
feedback for events. It includes the status enumeration and the main
response linkage table.
"""

import uuid
import enum
from sqlalchemy import Column, String, TIMESTAMP, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class ResponseStatus(str, enum.Enum):
    """
    Enumeration of user RSVP states.

    Attributes:
        PENDING: User has been invited but hasn't responded.
        ACCEPTED: User has confirmed attendance.
        DECLINED: User has rejected the invitation.
    """

    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class EventResponse(Base):
    """
    Database model representing a user's response to an event.

    This table acts as a join table between Events and Users, storing the
    current RSVP status and any custom answers provided during registration.

    Attributes:
        id (str): Primary Key UUID.
        event_id (str): Foreign Key to the Event.
        employee_id (str): Foreign Key to the User (Employee).
        response_data (dict): JSON payload containing answers to custom event questions.
        status (ResponseStatus): The current RSVP state (default: PENDING).
        submitted_at (datetime): When the response was first created.
        updated_at (datetime): When the response was last modified.
    """

    __tablename__ = "event_responses"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String(36), ForeignKey("events.id"), nullable=False)
    employee_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    response_data = Column(JSON, nullable=True)  # Answers to form questions
    status = Column(Enum(ResponseStatus), default=ResponseStatus.PENDING)
    submitted_at = Column(
        TIMESTAMP, server_default=func.now()
    )  # pylint: disable=not-callable
    updated_at = Column(
        TIMESTAMP, server_default=func.now(), onupdate=func.now()
    )  # pylint: disable=not-callable

    # Relationships
    event = relationship("Event", back_populates="responses")
