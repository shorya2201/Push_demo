"""
Common Schema Module.

Contains shared generic schemas used across multiple domains.
"""

from pydantic import BaseModel


class MessageResponse(BaseModel):
    """
    Generic response model for simple messages.
    Example: {"message": "Service is healthy"}
    """

    message: str
