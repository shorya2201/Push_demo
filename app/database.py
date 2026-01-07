"""
Database Connection and Session Management.

This module sets up the SQLAlchemy database engine, session factory, and the
declarative base for ORM models. It serves as the central point for database
configuration in the application.

Components:
    - engine: The SQLAlchemy engine that manages the connection to the database.
    - SessionLocal: A factory for creating new database sessions.
    - Base: The base class for all SQLAlchemy ORM models.
    - get_db: A FastAPI dependency for managing database sessions per request.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# Create engine (Check_same_thread=False is only for SQLite, remove for MySQL)
# The engine is the starting point for any SQLAlchemy application.
engine = create_engine(settings.DATABASE_URL)

# Create a configured "Session" class
# SessionLocal is a factory: each time you instantiate it, you get a new Session.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for our models
# All model classes (e.g., User, Event) will inherit from this Base.
Base = declarative_base()


# Dependency to get DB session
def get_db():
    """
    Creates and yields a database session for a single request.

    This function is designed to be used as a FastAPI dependency. It ensures
    that a new database session is created for each request and properly
    closed after the request is processed, even if an error occurs.

    Yields:
        Session: An active SQLAlchemy database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
