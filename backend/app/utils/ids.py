"""
ID generation utilities for the QA system.
Uses ULID for sortable, URL-safe identifiers.
"""

import uuid
from ulid import new, parse
from typing import Union


def generate_ulid() -> str:
    """Generate a new ULID string."""
    return str(new())


def generate_uuid() -> str:
    """Generate a new UUID4 string."""
    return str(uuid.uuid4())


def is_valid_ulid(value: str) -> bool:
    """Check if a string is a valid ULID."""
    try:
        parse(value)
        return True
    except ValueError:
        return False


def is_valid_uuid(value: str) -> bool:
    """Check if a string is a valid UUID."""
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


def is_valid_id(value: str) -> bool:
    """Check if a string is a valid ID (ULID or UUID)."""
    return is_valid_ulid(value) or is_valid_uuid(value)


def parse_id(value: Union[str, uuid.UUID]) -> str:
    """Parse various ID types to string."""
    if isinstance(value, uuid.UUID):
        return str(value)
    return value