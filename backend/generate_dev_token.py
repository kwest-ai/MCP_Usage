#!/usr/bin/env python3
"""
Generate a development JWT token for testing API endpoints
"""
import sys
import os
import uuid
sys.path.append('/Users/krkaushikkumar/Desktop/K/backend')

from app.security.auth import create_access_token

# Create a development token with consistent format matching frontend
dev_user_id = "dev-user-123"
dev_tenant_id = "550e8400-e29b-41d4-a716-446655440000"
dev_project_id = "default-project-123"

token = create_access_token(
    user_id=dev_user_id,
    tenant_id=dev_tenant_id,
    project_id=dev_project_id,
    email="dev@example.com",
    roles=["admin", "developer"]
)

print(f"Development User ID: {dev_user_id}")
print(f"Development Tenant ID: {dev_tenant_id}")
print(f"Development Project ID: {dev_project_id}")
print(f"JWT Token: {token}")
print("\nTo use this token, add this header to your API requests:")
print(f"Authorization: Bearer {token}")
print("\nFor SSE connections, use as query parameter:")
print(f"?token={token}")