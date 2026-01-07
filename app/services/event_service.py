from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime
from app.models.event import Event, EventStatus
from app.services.audit_service import AuditService  # Ensure this is imported


class EventService:
    """
    Service class for handling administrative event operations.

    This service manages high-level event lifecycle actions restricted to administrators,
    including moderation (approve/reject), suspension, and retrieving all system events.
    It integrates with the AuditService to log all state-changing actions.
    """

    @staticmethod
    def get_all_events_admin(db: Session, skip: int, limit: int):
        """
        Retrieves a paginated list of all events in the system for administrative monitoring.

        Args:
            db (Session): The active database session.
            skip (int): The number of records to skip (offset).
            limit (int): The maximum number of records to return.

        Returns:
            List[Event]: A list of event objects.
        """
        return db.query(Event).offset(skip).limit(limit).all()

    @staticmethod
    def moderate_event(
        db: Session, event_id: str, action: str, user_id: str, ip_address: str = None
    ):
        """
        Approves or rejects a submitted event and logs the decision.

        This method updates the event status based on the admin's action ('approve' or 'reject')
        and records the moderation action in the audit logs.

        Args:
            db (Session): The active database session.
            event_id (str): The UUID of the event to moderate.
            action (str): The action to perform. Must be 'approve' or 'reject'.
            user_id (str): The UUID of the admin performing the moderation.
            ip_address (str, optional): The IP address of the admin client. Defaults to None.

        Raises:
            HTTPException (404): If the event is not found.
            HTTPException (400): If the action provided is invalid.

        Returns:
            Event: The updated event object.
        """
        event = db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise HTTPException(404, "Event not found")

        # Capture old status for the log
        old_status = str(event.status)
        new_status = None

        if action == "approve":
            event.status = EventStatus.PUBLISHED
            new_status = "published"
        elif action == "reject":
            event.status = EventStatus.DRAFT
            new_status = "draft"
        else:
            raise HTTPException(400, "Invalid action")

        db.commit()

        # Audit Log
        AuditService.log_action(
            db=db,
            user_id=user_id,
            action=f"EVENT_{action.upper()}",
            event_id=event_id,
            changes={"previous_status": old_status, "new_status": new_status},
            ip_address=ip_address,
        )
        return event

    @staticmethod
    def suspend_event(db: Session, event_id: str, user_id: str, ip_address: str = None):
        """
        Suspends (cancels) an event immediately and marks it as deleted.

        This is a destructive admin action used to take down events violating policies.
        It updates the status to 'CANCELLED' and sets the 'deleted_at' timestamp.

        Args:
            db (Session): The active database session.
            event_id (str): The UUID of the event to suspend.
            user_id (str): The UUID of the admin performing the suspension.
            ip_address (str, optional): The IP address of the admin client. Defaults to None.

        Raises:
            HTTPException (404): If the event is not found.

        Returns:
            dict: A confirmation message indicating the event was suspended.
        """
        event = db.query(Event).filter(Event.id == event_id).first()
        if not event:
            raise HTTPException(404, "Event not found")

        old_status = str(event.status)

        event.status = EventStatus.CANCELLED
        event.deleted_at = datetime.now()
        db.commit()

        AuditService.log_action(
            db=db,
            user_id=user_id,
            action="SUSPEND_EVENT",
            event_id=event_id,
            changes={"old_status": old_status, "new_status": "suspended"},
            ip_address=ip_address,
        )
        return {"message": "Event suspended"}
