"""
Auth Middleware and API Endpoint Tests.

This module contains integration tests for the core Authentication system and
Middleware functionality using `TestClient`. It simulates real HTTP requests
to the FastAPI application to verify:

1. User Registration (Happy Path).
2. User Login and Token Generation.
3. Access to Protected Endpoints (using Bearer Tokens).
4. Rate Limiting Middleware (Security).
"""

from fastapi.testclient import TestClient
from app.main import app

# Initialize the TestClient with the FastAPI app instance.
client = TestClient(app)


def test_register_user():
    """
    Test the User Registration Endpoint (/api/auth/register).

    Scenario:
        - Send a valid payload with a new email and password.

    Expectation:
        - Status Code: 201 (Created).
        - Response Body: Should contain the registered email address.
    """
    response = client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "password": "Password123!",
            "first_name": "Test",
            "last_name": "User",
            "role": "employee",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"


def test_login_user():
    """
    Test the User Login Endpoint (/api/auth/login).

    Scenario:
        - Send valid credentials (username/password) via form data.
        - Note: This test relies on 'test@example.com' usually being present
          (or created in a prior step depending on the test runner order).

    Expectation:
        - Status Code: 200 (OK).
        - Response Body: Must contain an 'access_token'.

    Returns:
        str: The raw JWT access token (useful for subsequent authenticated tests).
    """
    # Login
    response = client.post(
        "/api/auth/login",
        data={"username": "test@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    return response.json()["access_token"]


def test_me_endpoint():
    """
    Test the Protected Profile Endpoint (/api/auth/me).

    Scenario:
        - Authenticate a user to get a valid token.
        - Send a GET request with the 'Authorization: Bearer <token>' header.

    Expectation:
        - Status Code: 200 (OK).
        - Response Body: Should return the profile of the logged-in user.
    """
    token = test_login_user()
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_rate_limiter():
    """
    Test the Rate Limiting Middleware.

    Scenario:
        - Simulate a burst of traffic by sending 105 requests rapidly.
        - The configured limit is 100 requests per minute.

    Expectation:
        - The first 100 requests should pass (or fail for other reasons).
        - The 101st+ request should define a 429 Too Many Requests error.
        - Response Body: Should contain the specific rate limit error message.
    """
    # Send 105 requests rapidly (limit is 100)
    for _ in range(105):
        client.get("/")

    response = client.get("/")
    assert response.status_code == 429
    assert response.json()["detail"] == "Rate limit exceeded. Try again later."
