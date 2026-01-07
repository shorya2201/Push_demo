# app/services/audit_service.py
from sqlalchemy.orm import Session
from app.models.user import AuditLog


class AuditService:
    @staticmethod
    def log_action(
        db: Session,
        user_id: str,
        action: str,
        event_id: str = None,
        changes: dict = None,
        ip_address: str = None,
    ):
        """
        Records a user or system action into the audit logs for accountability.

        This utility function creates a new entry in the `audit_logs` table.
        It is designed to track critical operations such as user suspensions,
        event moderations, or updates, providing a history of who did what and when.

        Args:
            db (Session): The active SQLAlchemy database session.
            user_id (str): The UUID of the user performing the action (e.g., the Admin).
            action (str): A descriptive key for the action type (e.g., "SUSPEND_EVENT", "ACTIVATE_USER").
            event_id (str, optional): The UUID of the target event, if this action relates to a specific event. Defaults to None.
            changes (dict, optional): A dictionary containing details of the change (e.g., {'old_status': 'active', 'new_status': 'suspended'}). Defaults to None.
            ip_address (str, optional): The IP address of the client making the request. Defaults to None.

        Returns:
            AuditLog: The newly created AuditLog database object.
        """
        new_log = AuditLog(
            user_id=user_id,
            action=action,
            event_id=event_id,
            changes=changes,
            ip_address=ip_address,
        )
        db.add(new_log)
        db.commit()
        db.refresh(new_log)
        return new_log
