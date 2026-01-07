"""
Email Database Models.

This module defines the SQLAlchemy models and Enumerations required for the
application's email notification system. It includes:
- Email Templates: Configurable message layouts for different event stages.
- Email Logs: Audit trails for tracking email delivery statuses.
"""

import uuid
import enum
from sqlalchemy import Column, String, Text, TIMESTAMP, ForeignKey, Enum, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class EmailTemplateType(str, enum.Enum):
    """
    Enumeration of supported email template categories.

    Used to categorize templates for specific triggers within the event lifecycle.
    """

    INVITATION = "invitation"
    REMINDER = "reminder"
    FOLLOWUP = "followup"
    CONFIRMATION = "confirmation"
    UPDATE = "update"


class EmailStatus(str, enum.Enum):
    """
    Enumeration of email delivery states.

    Used for tracking the lifecycle of an individual email message in logs.
    """

    SENT = "sent"
    FAILED = "failed"
    BOUNCED = "bounced"
    OPENED = "opened"
    CLICKED = "clicked"


class EmailTemplate(Base):
    """
    Database model representing a reusable email configuration.

    Templates are linked to specific events and define the subject, content,
    and sending rules for automated communications.

    Attributes:
        id (str): Primary key UUID.
        event_id (str): Foreign key linking to the Event.
        template_type (EmailTemplateType): The category of the email (e.g., invitation).
        subject (str): The subject line of the email.
        body (str): The main content of the email.
        send_condition (dict): JSON object defining rules for when this email triggers.
        is_active (bool): Flag to enable or disable the template.
        created_at (datetime): Timestamp of creation.
        updated_at (datetime): Timestamp of the last update.
    """

    __tablename__ = "email_templates"  #

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String(36), ForeignKey("events.id"), nullable=False)
    template_type = Column(Enum(EmailTemplateType), nullable=False)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    send_condition = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(
        TIMESTAMP, server_default=func.now()  # pylint: disable=not-callable
    )
    updated_at = Column(
        TIMESTAMP,
        server_default=func.now(),  # pylint: disable=not-callable
        onupdate=func.now(),  # pylint: disable=not-callable
    )


class EmailLog(Base):
    """
    Database model for tracking the history of sent emails.

    This table serves as an audit log to monitor delivery success, failures,
    and user engagement (opens/clicks).

    Attributes:
        id (str): Primary key UUID.
        event_id (str): The event context this email belongs to.
        employee_id (str): The recipient user ID.
        email_template_id (str): The template used to generate the email.
        sent_at (datetime): When the email was dispatched.
        status (EmailStatus): The current delivery status.
        error_message (str): Technical details if the email failed to send.
    """

    __tablename__ = "email_logs"  #

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String(36), ForeignKey("events.id"), nullable=False)
    employee_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    email_template_id = Column(
        String(36), ForeignKey("email_templates.id"), nullable=True
    )
    sent_at = Column(
        TIMESTAMP, server_default=func.now()  # pylint: disable=not-callable
    )
    status = Column(Enum(EmailStatus), default=EmailStatus.SENT)
    error_message = Column(Text, nullable=True)  # For Admin Monitoring

    # Relationships
    event = relationship("Event", back_populates="email_logs")
