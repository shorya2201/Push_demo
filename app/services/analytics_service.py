from sqlalchemy.orm import Session
from sqlalchemy import func, desc, cast, Date
from app.models.event import Event
from app.models.response import EventResponse, ResponseStatus
from app.models.user import User, Department, AuditLog

# from app.models.email import EmailLog


class AnalyticsService:
    """
    Service layer for aggregating system statistics and retrieving audit logs.

    This class handles complex database queries involving aggregations,
    grouping, and multi-table joins to provide data for the admin dashboard.
    """

    @staticmethod
    def get_dashboard_stats(db: Session) -> dict:
        """
        Calculates high-level metrics and trends for the main dashboard.

        This method performs several queries to aggregate:
        1. Total event and response counts.
        2. Acceptance rate percentages.
        3. The top 5 departments based on event creation volume.
        4. A 7-day trend of event creation activity.

        Args:
            db (Session): The SQLAlchemy database session.

        Returns:
            dict: A dictionary matching the DashboardStats schema, containing:
                - total_events (int)
                - average_response_rate (float)
                - most_active_departments (List[dict]): Name and count of top depts.
                - event_trends (List[dict]): Daily event counts.
        """
        total_events = db.query(Event).count()
        total_resp = db.query(EventResponse).count()
        accepted = (
            db.query(EventResponse)
            .filter(EventResponse.status == ResponseStatus.ACCEPTED)
            .count()
        )
        avg_rate = (accepted / total_resp * 100) if total_resp > 0 else 0

        # Join User and Department to group events by Department name
        active_depts = (
            db.query(
                Department.name, func.count(Event.id)  # pylint: disable=not-callable
            )  # pylint: disable=not-callable
            .join(User, Event.created_by_user_id == User.id)
            .join(Department, User.department_id == Department.id)
            .group_by(Department.name)
            .order_by(desc(func.count(Event.id)))  # pylint: disable=not-callable
            .limit(5)
            .all()
        )

        # Cast timestamp to Date to group by day
        trends = (
            db.query(
                cast(Event.created_at, Date).label("date"), func.count(Event.id) # pylint: disable=not-callable
            )  # pylint: disable=not-callable
            .group_by("date")
            .limit(7)
            .all()
        )

        return {
            "total_events": total_events,
            "average_response_rate": round(avg_rate, 2),
            "most_active_departments": [
                {"name": row[0], "event_count": row[1]} for row in active_depts
            ],
            "event_trends": [{"date": str(row[0]), "count": row[1]} for row in trends],
        }

    @staticmethod
    def get_audit_logs(db: Session, skip: int = 0, limit: int = 50) -> list[dict]:
        """
        Retrieves a paginated list of system audit logs.

        Performs an outer join with the User table to enrich log entries
        with the email address of the actor, if available.

        Args:
            db (Session): The SQLAlchemy database session.
            skip (int, optional): Number of records to skip (offset). Defaults to 0.
            limit (int, optional): Maximum number of records to return. Defaults to 50.

        Returns:
            list[dict]: A list of flattened dictionaries containing log details
                        and the 'user_email' (str or None).
        """
        logs = (
            db.query(AuditLog, User.email)
            .outerjoin(User, AuditLog.user_id == User.id)
            .order_by(desc(AuditLog.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [
            {
                "id": l.id,
                "action": l.action,
                "changes": l.changes,
                "created_at": l.created_at,
                "user_email": e,
                "event_id": l.event_id,
            }
            for l, e in logs
        ]
