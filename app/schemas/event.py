"""
Event Schema Module.

This module defines Pydantic models for Event operations.
"""

from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class EventResponse(BaseModel):
    """
    Public-facing output schema for Event details.
    """

    id: str
    title: str
    description: Optional[str] = None
    location: str
    event_date: datetime
    event_end_date: Optional[datetime] = None
    rsvp_deadline: Optional[datetime] = None

    # Status & Settings
    status: str
    visibility_type: str
    max_capacity: Optional[int] = None
    allow_response_editing: Optional[bool] = None

    # Audit fields
    created_by_user_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
