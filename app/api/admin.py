"""
Admin API Router.

This module provides API endpoints for administrative tasks, including:
- Event management (retrieval, moderation, suspension)
- User management (listing, suspending, activating)
- System analytics and audit logs
- Email logging

All endpoints in this router are protected and require the 'admin' role.
"""

from typing import List

# from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

# Database & Dependencies
from app.database import get_db
from app.dependencies import require_role, get_current_active_admin

# Models
from app.models import user as user_model
from app.models import email as email_model

# Schemas
from app.schemas.event import EventResponse
from app.schemas import user as user_schema
from app.schemas import admin as admin_schema

# Services
from app.services.audit_service import AuditService
from app.services.analytics_service import AnalyticsService
from app.services.event_service import EventService


router = APIRouter(
    prefix="/admin",
    tags=["Admin Panel"],
    # This dependency secures ALL endpoints below to the 'admin' role.
    dependencies=[Depends(require_role(["admin"]))],
)

# ==============================================================================
#                               EVENT MANAGEMENT
# ==============================================================================


@router.get("/events", response_model=List[EventResponse])
def get_events(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    """
    Retrieve a paginated list of all events for administrative review.

    Unlike standard event listings, this endpoint returns ALL events regardless
    of their visibility settings or status (e.g., draft, archived).

    Args:
        skip (int, optional): The number of records to skip for pagination. Defaults to 0.
        limit (int, optional): The maximum number of records to return. Defaults to 20.
        db (Session): The database session dependency.

    Returns:
        List[EventResponse]: A list of event objects.
    """
    return EventService.get_all_events_admin(db, skip, limit)


@router.get("/events/statistics", response_model=admin_schema.EventStatistics)
def get_stats(db: Session = Depends(get_db)):
    """
    Get system-wide dashboard statistics.

    Provides high-level metrics for the admin dashboard, including total events created,
    average response rates, most active departments, and monthly trends.

    Args:
        db (Session): The database session dependency.

    Returns:
        EventStatistics: An object containing aggregated statistical data.
    """
    return AnalyticsService.get_dashboard_stats(db)


@router.put(
    "/events/{event_id}/moderate", response_model=admin_schema.ModerateEventResponse
)
def moderate(
    event_id: str,
    req: admin_schema.ModerateEventRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_admin),
):
    """
    Moderate a specific event (Approve or Reject).

    Used when an event approval workflow is enabled. Updates the event status
    and logs the moderation action in the audit log.

    Args:
        event_id (UUID): The unique identifier of the event.
        req (ModerateEventRequest): The request body containing the action ('approve' or 'reject') and optional comments.
        request (Request): The raw HTTP request (used to capture IP address).
        db (Session): The database session dependency.
        current_user: The currently authenticated admin user.

    Returns:
        ModerateEventResponse: An object containing the success message and the new status of the event.
    """
    updated_status = EventService.moderate_event(
        db=db,
        event_id=event_id,
        action=req.action,
        user_id=current_user.id,
        ip_address=request.client.host,
    )

    return admin_schema.ModerateEventResponse(
        message=f"Event has been successfully {req.action}d",
        event_id=event_id,
        new_status=updated_status.status.value,
    )


# @router.put(
#     "/events/{event_id}/suspend", response_model=admin_schema.EventActionResponse
# )
# def suspend_event_endpoint(
#     event_id: str,
#     request: Request,
#     db: Session = Depends(get_db),
#     current_user=Depends(get_current_active_admin),
# ):
#     """
#     Suspend a specific event immediately.

#     Prevents further interactions with the event (e.g., RSVPs) and hides it from
#     standard views. This is typically used for policy violations.

#     Args:
#         event_id (UUID): The unique identifier of the event.
#         request (Request): The raw HTTP request (used to capture IP address).
#         db (Session): The database session dependency.
#         current_user: The currently authenticated admin user.

#     Returns:
#         EventActionResponse: Confirmation that the event was suspended.
#     """
#     EventService.suspend_event(
#         db=db,
#         event_id=event_id,
#         user_id=current_user.id,
#         ip_address=request.client.host,
#     )

#     return admin_schema.EventActionResponse(
#         message="Event has been suspended successfully",
#         event_id=event_id,
#         action_taken="suspended",
#     )


# ==============================================================================
#                               USER MANAGEMENT
# ==============================================================================


@router.get("/users", response_model=List[user_schema.UserResponse])
def get_all_users(db: Session = Depends(get_db)):
    """
    Retrieve a list of all registered users.

    Args:
        db (Session): The database session dependency.

    Returns:
        List[UserResponse]: A list of all user profiles.
    """
    users = db.query(user_model.User).all()
    return users


@router.put("/users/{user_id}/suspend", response_model=admin_schema.UserStatusResponse)
def suspend_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_admin),
):
    """
    Suspend a specific user account.

    Revokes login access for the user immediately. The user will not be able
    to authenticate until activated again.

    Args:
        user_id (UUID): The unique identifier of the user to suspend.
        request (Request): The raw HTTP request (used to capture IP address).
        db (Session): The database session dependency.
        current_user: The currently authenticated admin user.

    Returns:
        UserStatusResponse: Confirmation of suspension including the new `is_active` status (False).

    Raises:
        HTTPException: If the user is not found (404) or is already suspended (400).
    """
    # 1. Find User
    user = db.query(user_model.User).filter(user_model.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 2. Update Status
    if not user.is_active:
        raise HTTPException(status_code=400, detail="User is already suspended")

    user.is_active = False
    db.commit()

    # 3. Log Action
    AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="SUSPEND_USER",
        changes={"target_user_id": str(user_id), "status": "suspended"},
        ip_address=request.client.host,
    )

    # 4. Return Specific Schema
    return admin_schema.UserStatusResponse(
        message="User account has been suspended", user_id=user_id, is_active=False
    )


@router.put("/users/{user_id}/activate", response_model=admin_schema.UserStatusResponse)
def activate_user(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_admin),
):
    """
    Force activate a specific user account.

    Restores login access for a previously suspended user.

    Args:
        user_id (UUID): The unique identifier of the user to activate.
        request (Request): The raw HTTP request (used to capture IP address).
        db (Session): The database session dependency.
        current_user: The currently authenticated admin user.

    Returns:
        UserStatusResponse: Confirmation of activation including the new `is_active` status (True).

    Raises:
        HTTPException: If the user is not found (404) or is already active (400).
    """
    # 1. Find User
    user = db.query(user_model.User).filter(user_model.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 2. Update Status
    if user.is_active:
        raise HTTPException(status_code=400, detail="User is already active")

    user.is_active = True
    db.commit()
    db.refresh(user)

    # 3. Log Action
    AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="ACTIVATE_USER",
        changes={"target_user_id": str(user_id), "status": "active"},
        ip_address=request.client.host,
    )

    # 4. Return Specific Schema
    return admin_schema.UserStatusResponse(
        message="User activated successfully", user_id=user_id, is_active=True
    )


# ==============================================================================
#                               SYSTEM LOGS
# ==============================================================================


@router.get("/audit-logs", response_model=List[admin_schema.AuditLogResponse])
def get_logs(db: Session = Depends(get_db)):
    """
    Retrieve system audit logs.

    Provides a history of administrative actions (e.g., who suspended a user,
    who moderated an event), including timestamps and IP addresses.

    Args:
        db (Session): The database session dependency.

    Returns:
        List[AuditLogResponse]: A list of audit log entries.
    """
    return AnalyticsService.get_audit_logs(db)


@router.get("/email-logs", response_model=List[admin_schema.EmailLogResponse])
def get_email_logs(db: Session = Depends(get_db)):
    """
    Retrieve a log of sent emails.

    Returns the most recent 100 email logs, including status (sent/failed),
    template type, and recipient details.

    Args:
        db (Session): The database session dependency.

    Returns:
        List[EmailLogResponse]: A list of email log entries.
    """
    # Ensure proper type conversion for UUIDs if necessary
    logs = db.query(email_model.EmailLog).limit(100).all()
    return logs
