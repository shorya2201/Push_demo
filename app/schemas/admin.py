"""
Admin Schema Module.

This module defines Pydantic models used exclusively for administrative operations,
including:
- Event Moderation (Requests & Responses)
- User Status Management (Suspension/Activation)
- System Statistics & Analytics
- Audit & Email Logs
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# --- Event Actions ---


class ModerateEventRequest(BaseModel):
    """
    Request schema for moderating an event.
    """

    action: str = Field(
        ...,
        pattern="^(approve|reject)$",
        example="approve",
        description="Action to perform",
    )
    comments: Optional[str] = Field(
        None, example="Looks good to go.", description="Optional reason for the action"
    )


class ModerateEventResponse(BaseModel):
    """
    Response model for event moderation actions.
    """

    message: str = Field(..., example="Event has been successfully approved")
    event_id: str
    new_status: str = Field(..., example="published")


class EventActionResponse(BaseModel):
    """
    Response model for event suspension actions.
    """

    message: str = Field(..., example="Event has been suspended successfully")
    event_id: str
    action_taken: str = Field(..., example="suspended")


# --- User Actions (Admin Side) ---


class UserStatusResponse(BaseModel):
    """
    Response model for suspending or activating a user.
    """

    message: str = Field(..., example="User account has been suspended")
    user_id: str
    is_active: bool = Field(..., description="The new active status of the user")


class UserSuspendRequest(BaseModel):
    """
    Request schema for administrative user status changes.
    """

    is_active: bool = Field(..., description="True to activate, False to suspend")


# --- Statistics & Dashboard (Merged from analytics.py) ---


class DepartmentActivity(BaseModel):
    """
    Data model representing activity metrics for a specific department.
    """

    name: str
    event_count: int


class EventTrend(BaseModel):
    """
    Data model representing event frequency over a specific time point.
    """

    date: str
    count: int


class EventStatistics(BaseModel):
    """
    Aggregated statistics model for the main admin dashboard.
    """

    total_events: int
    average_response_rate: float
    most_active_departments: List[DepartmentActivity]
    event_trends: List[EventTrend]
    # Note: 'monthly_trends' from your snippet was replaced by the more detailed 'event_trends' list


# --- Logs ---


class AuditLogResponse(BaseModel):
    """
    Output schema for system audit logs.
    """

    id: str
    user_email: str
    action: str

    event_id: Optional[str] = None
    created_at: datetime
    changes: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class EmailLogResponse(BaseModel):
    """
    Output schema for system email audit logs.
    """

    id: str
    recipient: str
    template_type: str
    subject: Optional[str] = None
    status: str  # e.g., "SENT", "FAILED"
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)
