"""
JWT authentication and authorization for the QA test execution service.
Handles token validation, tenant scoping, and security middleware.
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, status, Query, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

# Security scheme
security = HTTPBearer()


class JWTPayload(BaseModel):
    """JWT token payload structure."""
    sub: str  # Subject (user ID)
    tenant_id: str  # Tenant ID for multi-tenancy
    user_id: str  # User ID (same as sub for compatibility)
    project_id: str  # Project ID for project scoping
    aud: str  # Audience
    iss: str  # Issuer
    exp: int  # Expiration timestamp
    iat: int  # Issued at timestamp
    email: Optional[str] = None
    roles: list[str] = []


class AuthenticatedUser(BaseModel):
    """Authenticated user information."""
    user_id: str
    tenant_id: str
    project_id: str
    email: Optional[str] = None
    roles: list[str] = []


class JWTValidator:
    """JWT token validator with caching and tenant validation."""
    
    def __init__(self):
        self.settings = get_settings()
        self._public_key_cache = None
    
    @property
    def public_key(self) -> Optional[str]:
        """Get JWT public key for token verification."""
        if self._public_key_cache is None:
            self._public_key_cache = self.settings.jwt_public_key
        return self._public_key_cache
    
    def validate_token(self, token: str) -> JWTPayload:
        """
        Validate JWT token and return payload.
        
        Args:
            token: JWT token string
            
        Returns:
            JWTPayload with validated claims
            
        Raises:
            HTTPException: If token is invalid
        """
        try:
            # Decode without verification first to get algorithm
            unverified = jwt.decode(token, options={"verify_signature": False})
            algorithm = unverified.get("alg", "RS256")
            
            if not self.public_key:
                # For development/testing, allow bypassing signature verification
                if self.settings.app_env == "dev":
                    logger.warning("JWT signature verification disabled in development mode")
                    payload_dict = unverified
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="JWT public key not configured"
                    )
            else:
                # Verify signature and decode
                payload_dict = jwt.decode(
                    token,
                    self.public_key,
                    algorithms=[algorithm],
                    audience=self.settings.jwt_audience,
                    issuer=self.settings.jwt_issuer,
                    options={
                        "verify_exp": True,
                        "verify_aud": True,
                        "verify_iss": True
                    }
                )
            
            # Validate required claims
            if "sub" not in payload_dict:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing subject claim in token"
                )
            
            if "tenant_id" not in payload_dict:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing tenant_id claim in token"
                )
            
            # Ensure user_id exists (same as sub)
            if "user_id" not in payload_dict:
                payload_dict["user_id"] = payload_dict["sub"]
            
            # Ensure project_id exists (default to tenant_id if not present)
            if "project_id" not in payload_dict:
                payload_dict["project_id"] = payload_dict.get("tenant_id", "default-project")
            
            # Create validated payload
            payload = JWTPayload(**payload_dict)
            
            logger.debug("JWT token validated successfully",
                        user_id=payload.sub,
                        tenant_id=payload.tenant_id)
            
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("JWT token expired")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except jwt.InvalidTokenError as e:
            logger.warning("Invalid JWT token", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        except Exception as e:
            logger.error("JWT validation error", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token validation failed"
            )


# Global validator instance
_jwt_validator: Optional[JWTValidator] = None


def get_jwt_validator() -> JWTValidator:
    """Get JWT validator singleton."""
    global _jwt_validator
    if _jwt_validator is None:
        _jwt_validator = JWTValidator()
    return _jwt_validator


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> AuthenticatedUser:
    """
    FastAPI dependency to get the current authenticated user.
    
    Args:
        credentials: HTTP Authorization credentials
        
    Returns:
        AuthenticatedUser with validated information
        
    Raises:
        HTTPException: If authentication fails
    """
    validator = get_jwt_validator()
    payload = validator.validate_token(credentials.credentials)
    
    return AuthenticatedUser(
        user_id=payload.sub,
        tenant_id=payload.tenant_id,
        project_id=payload.project_id,
        email=payload.email,
        roles=payload.roles
    )


async def get_tenant_id(user: AuthenticatedUser = Depends(get_current_user)) -> str:
    """
    FastAPI dependency to get the current tenant ID.
    
    Args:
        user: Authenticated user
        
    Returns:
        Tenant ID string
    """
    return user.tenant_id


def require_role(required_role: str):
    """
    Create a dependency that requires a specific role.
    
    Args:
        required_role: Role name required for access
        
    Returns:
        FastAPI dependency function
    """
    async def role_checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if required_role not in user.roles:
            logger.warning("Access denied - insufficient privileges",
                          user_id=user.user_id,
                          required_role=required_role,
                          user_roles=user.roles)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{required_role}' required"
            )
        return user
    
    return role_checker


def require_permissions(*required_permissions: str):
    """
    Create a dependency that requires specific permissions.
    
    Args:
        required_permissions: Permission names required for access
        
    Returns:
        FastAPI dependency function
    """
    async def permission_checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        # For simplicity, treating roles as permissions
        # In a full implementation, you'd have a separate permissions system
        user_permissions = set(user.roles)
        required_perms = set(required_permissions)
        
        if not required_perms.issubset(user_permissions):
            missing_perms = required_perms - user_permissions
            logger.warning("Access denied - insufficient permissions",
                          user_id=user.user_id,
                          required_permissions=list(required_permissions),
                          user_roles=user.roles,
                          missing_permissions=list(missing_perms))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permissions required: {', '.join(missing_perms)}"
            )
        return user
    
    return permission_checker


def create_access_token(
    user_id: str,
    tenant_id: str,
    project_id: Optional[str] = None,
    email: Optional[str] = None,
    roles: list[str] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a JWT access token (for testing purposes).
    In production, tokens should be created by the authentication service.
    
    Args:
        user_id: User identifier
        tenant_id: Tenant identifier
        project_id: Project identifier (defaults to tenant_id if not provided)
        email: User email
        roles: User roles
        expires_delta: Token expiration time
        
    Returns:
        JWT token string
    """
    settings = get_settings()
    
    if expires_delta is None:
        expires_delta = timedelta(hours=24)
    
    if project_id is None:
        project_id = f"default-project-{user_id[-3:]}"  # Use last 3 chars for variety
    
    now = datetime.utcnow()
    payload = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "user_id": user_id,  # Include explicit user_id field
        "project_id": project_id,  # Include project_id field
        "aud": settings.jwt_audience,
        "iss": settings.jwt_issuer,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "email": email,
        "roles": roles or []
    }
    
    # For development, use a simple secret key
    # In production, use proper key management
    secret_key = settings.vnc_token_secret  # Reusing existing secret for simplicity
    
    token = jwt.encode(payload, secret_key, algorithm="HS256")
    
    logger.debug("Access token created",
                user_id=user_id,
                tenant_id=tenant_id,
                expires_at=payload["exp"])
    
    return token


def validate_tenant_scope(resource_tenant_id: str, user: AuthenticatedUser) -> None:
    """
    Validate that a user has access to a tenant-scoped resource.
    
    Args:
        resource_tenant_id: Tenant ID of the resource
        user: Authenticated user
        
    Raises:
        HTTPException: If user doesn't have access to the tenant
    """
    # Ensure both values are strings for comparison
    resource_tenant_str = str(resource_tenant_id)
    user_tenant_str = str(user.tenant_id)
    
    if resource_tenant_str != user_tenant_str:
        logger.warning("Access denied - tenant mismatch",
                      user_id=user.user_id,
                      user_tenant=user_tenant_str,
                      resource_tenant=resource_tenant_str)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to resource"
        )


async def get_current_user_sse(
    token: Optional[str] = Query(None, description="JWT token for SSE authentication"),
    authorization: Optional[str] = Query(None, description="Authorization header value")
) -> AuthenticatedUser:
    """
    FastAPI dependency for SSE authentication using query parameters.
    
    Args:
        token: JWT token from query parameter
        authorization: Authorization header value from query parameter
        
    Returns:
        AuthenticatedUser with validated information
        
    Raises:
        HTTPException: If authentication fails
    """
    logger.info("SSE authentication attempt", 
                token_present=token is not None,
                authorization_present=authorization is not None,
                token_preview=token[:20] + "..." if token else None,
                authorization_preview=authorization[:20] + "..." if authorization else None)
    
    validator = get_jwt_validator()
    
    # Try to extract token from different sources
    jwt_token = None
    
    if token:
        jwt_token = token
        logger.info("Using token from query parameter", token_length=len(token))
    elif authorization:
        # Handle "Bearer <token>" format
        if authorization.startswith("Bearer "):
            jwt_token = authorization[7:]
            logger.info("Using token from authorization header (Bearer format)", token_length=len(jwt_token))
        else:
            jwt_token = authorization
            logger.info("Using token from authorization header (raw format)", token_length=len(jwt_token))
    
    if not jwt_token:
        logger.warning("No token provided for SSE authentication")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authentication token required"
        )
    
    try:
        # Validate the token
        logger.info("Attempting to validate JWT token", token_preview=jwt_token[:20] + "...")
        payload = validator.validate_token(jwt_token)
        logger.info("JWT token validation successful", user_id=payload.user_id)
        
        user = AuthenticatedUser(
            user_id=payload.user_id,
            tenant_id=payload.tenant_id,
            project_id=payload.project_id,
            email=payload.email,
            roles=payload.roles
        )
        
        logger.debug("SSE authentication successful", 
                    user_id=user.user_id,
                    tenant_id=user.tenant_id)
        
        return user
    except Exception as e:
        logger.error("SSE authentication failed", error=str(e), error_type=type(e).__name__)
        raise