"""
Rate Limiting Middleware.

This module implements a sliding window rate limiter for FastAPI/Starlette applications.
It uses Redis to track request timestamps per client IP address, ensuring that
clients do not exceed a defined number of requests within a specific time window.
"""

import time
import redis
from fastapi import Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import settings

# Initialize Redis
redis_client = redis.Redis(
    host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, decode_responses=True
)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce rate limits on incoming HTTP requests.

    This class implements a sliding window algorithm using Redis Sorted Sets (ZSET).
    It tracks the number of requests made by a specific IP address within
    a rolling time window.

    Attributes:
        limit (int): The maximum number of allowed requests.
        window (int): The time window in seconds (e.g., 60 for 1 minute).
    """

    def __init__(self, app, limit: int = 100, window: int = 60):
        """
        Initialize the RateLimitMiddleware.

        Args:
            app: The ASGI application instance.
            limit (int, optional): Maximum number of requests allowed within the window. Defaults to 100.
            window (int, optional): The duration of the sliding window in seconds. Defaults to 60.
        """
        super().__init__(app)
        self.limit = limit
        self.window = window

    async def dispatch(self, request: Request, call_next):
        """
        Intercept and process incoming requests to enforce rate limiting.

        This method performs the following steps via a Redis pipeline for atomicity:
        1. Identifies the client by IP address.
        2. Removes records older than the current window (sliding window).
        3. Adds the current request timestamp.
        4. Counts the total requests in the active window.
        5. Sets an expiry on the key to clean up unused data.

        Args:
            request (Request): The incoming HTTP request.
            call_next (callable): The next middleware or route handler.

        Returns:
            Response: The HTTP response from the application or a 429 error if limited.
        """
        # Identify user by IP (or user_id if authenticated)
        client_ip = request.client.host
        key = f"rate_limit:{client_ip}"

        # Current timestamp
        current_time = int(time.time())

        # Redis Transaction to count requests
        pipe = redis_client.pipeline()
        pipe.zremrangebyscore(key, 0, current_time - self.window)  # Remove old requests
        pipe.zadd(key, {str(current_time): current_time})  # Add current request
        pipe.zcard(key)  # Count requests
        pipe.expire(key, self.window)  # Set expiry
        _, _, request_count, _ = pipe.execute()

        if request_count > self.limit:
            return await self.handle_rate_limit_exceeded()

        response = await call_next(request)
        return response

    async def handle_rate_limit_exceeded(self):
        """
        Generate a 429 Too Many Requests response.

        Returns:
            JSONResponse: A JSON response with status code 429 and error details.
        """
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Too many requests",
                "detail": "Rate limit exceeded. Try again later.",
            },
        )
