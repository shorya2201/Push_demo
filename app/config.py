"""
Application Configuration Module.

This module defines the global configuration settings for the FastAPI application using
Pydantic's `BaseSettings`. It serves as a centralized source of truth for all environment
variables, ensuring type safety, validation, and consistent default values across the application.

Configuration Priority (Highest to Lowest):
1.  **System Environment Variables:** Values set in the OS environment (e.g., via `export`, Docker, or CI/CD).
2.  **Dotenv File (.env):** Values read from the `.env` file specified in the `Config` class.
3.  **Default Values:** The fallback values defined directly in the `Settings` class attributes.

Key Features:
-   **Type Validation:** Automatically converts environment variables to the correct Python types
    (e.g., converts the string "6379" to the integer 6379).
-   **Centralized Management:** All sensitive keys and infrastructure URLs are managed in one place.
-   **Case Sensitivity:** Variable names are case-sensitive by default (as configured in `Config`).

Usage:
    from app.config import settings

    # Accessing configuration
    print(f"Connecting to: {settings.DATABASE_URL}")
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Global Application Settings Model.

    This class defines the schema for the application's configuration. It maps environment
    variables to Python attributes with type hints.

    Attributes:
        PROJECT_NAME (str): The display name of the application.
        API_V1_STR (str): The URL prefix for version 1 API endpoints.

        DATABASE_URL (str): The SQLAlchemy connection string for the database.
                            EXPECTED FORMAT: dialect+driver://username:password@host:port/database
                            NOTE: If not found in env, defaults to a local dummy string.

        SECRET_KEY (str): A secret key used for cryptographic signing (e.g., generating JWTs).
                          SECURITY WARNING: This must be kept secret and complex in production.
        ALGORITHM (str): The encryption algorithm used for JWTs (Default: "HS256").
        ACCESS_TOKEN_EXPIRE_MINUTES (int): The lifetime of an access token in minutes.
        REFRESH_TOKEN_EXPIRE_DAYS (int): The lifetime of a refresh token in days.

        REDIS_HOST (str): The hostname or IP address of the Redis server.
        REDIS_PORT (int): The port number for the Redis server.
    """

    # --- Core Settings ---
    PROJECT_NAME: str = "Events RSVP System"
    API_V1_STR: str = "/api"

    # --- Database Settings ---
    # Pydantic will look for 'DATABASE_URL' in the environment or .env file.
    # If not found, it uses this default (which you should NOT change if using .env).
    DATABASE_URL: str = "mysql+pymysql://user:password@localhost/events_rsvp_db"

    # --- Security Settings ---
    SECRET_KEY: str = "your-super-secret-key-change-this"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Redis Settings ---
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    class Config:
        """
        Pydantic Configuration Class.

        attributes:
            env_file: The path to the dot-env file to load.
            case_sensitive: Whether environment variable names should be case sensitive.
        """

        env_file = ".env"
        case_sensitive = True


# Instantiate the settings object to be imported by other modules.
# This triggers the validation and loading of environment variables immediately.
settings = Settings()
