"""
Base schemas for API responses
"""

from typing import List, TypeVar, Generic
from pydantic import BaseModel, Field

T = TypeVar('T')


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response model"""
    items: List[T]
    total: int = Field(description="Total number of items")
    page: int = Field(description="Current page number")
    limit: int = Field(description="Items per page")
    pages: int = Field(description="Total number of pages")


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    detail: str = Field(None, description="Additional error details")


class SuccessResponse(BaseModel):
    """Success response model"""
    message: str = Field(description="Success message")
    data: dict = Field(None, description="Additional response data")