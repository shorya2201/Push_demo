"""
Main Entry Point for the Events RSVP System.

This module initializes the FastAPI application, sets up the database schema,
and registers the API routers and middleware. It serves as the central hub
where all components of the application come together.

Key Operations:
1. Database Initialization: Creates tables if they don't exist (`create_all`).
2. Router Registration: Mounts the Auth and Admin API routes.
3. App Configuration: Sets metadata like title and version.
"""

from fastapi import FastAPI
from app.database import engine
from app.models import Base
from app.api import auth, admin

# from app.middleware.rate_limiter import RateLimitMiddleware
# from app.dependencies import get_current_active_admin, get_db

# app/main.py (or app/models/__init__.py)
# Importing the model here ensures it is registered with SQLAlchemy before create_all() runs.
# from app.models.user import AuditLog
#
# Create Tables
# Automatically creates all tables defined in models inheriting from Base
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Events RSVP System", version="1.0.0")

# Register Middleware
# Rate Limiting protects the API from abuse (e.g., 100 requests per 60 seconds)
# app.add_middleware(RateLimitMiddleware, limit=100, window=60)

# Register Routers
# Mounts the endpoints from different modules under the "/api" prefix
app.include_router(auth.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/")
def root():
    """
    Root Health Check Endpoint.

    Provides a simple response to verify that the server is running and reachable.
    Useful for load balancers or uptime monitors.

    Returns:
        dict: A status message indicating the system is operational.
    """
    return {"message": "System Running"}
