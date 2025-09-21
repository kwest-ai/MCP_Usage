"""
Audit Logging and Telemetry System

Provides structured logging, audit events, and performance metrics collection
for the QA Test Execution Service.
"""

import json
import time
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from contextlib import contextmanager
from functools import wraps

import psutil
from fastapi import Request, Response
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, DateTime, Integer, Text, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func

from app.core.db import Base
from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

settings = get_settings()


class AuditEvent(Base):
    """Audit event model for tracking all system actions"""
    
    __tablename__ = "audit_events"
    __table_args__ = {'extend_existing': True}
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    tenant_id = Column(String(255), nullable=False, index=True)
    user_id = Column(String(255), nullable=True, index=True)
    session_id = Column(String(255), nullable=True, index=True)
    
    # Event identification
    event_type = Column(String(100), nullable=False, index=True)
    event_category = Column(String(50), nullable=False, index=True)
    event_action = Column(String(100), nullable=False)
    
    # Context
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(255), nullable=True, index=True)
    resource_name = Column(String(255), nullable=True)
    
    # Request details
    method = Column(String(10), nullable=True)
    path = Column(String(500), nullable=True)
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    duration_ms = Column(Float, nullable=True)
    
    # Data
    request_data = Column(JSONB, nullable=True)
    response_data = Column(JSONB, nullable=True)
    meta_data = Column(JSONB, nullable=True)
    
    # Status
    success = Column(Boolean, nullable=False, default=True)
    error_code = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Compliance
    sensitive_data = Column(Boolean, nullable=False, default=False)
    retention_days = Column(Integer, nullable=False, default=365)


class PerformanceMetric(Base):
    """Performance metrics model for system monitoring"""
    
    __tablename__ = "performance_metrics"
    __table_args__ = {'extend_existing': True}
    
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())
    tenant_id = Column(String(255), nullable=False, index=True)
    
    # Metric identification
    metric_name = Column(String(100), nullable=False, index=True)
    metric_type = Column(String(50), nullable=False)  # counter, gauge, histogram, timer
    metric_category = Column(String(50), nullable=False, index=True)
    
    # Values
    value = Column(Float, nullable=False)
    count = Column(Integer, nullable=True)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    avg_value = Column(Float, nullable=True)
    
    # Context
    labels = Column(JSONB, nullable=True)
    tags = Column(JSONB, nullable=True)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    window_start = Column(DateTime(timezone=True), nullable=True)
    window_end = Column(DateTime(timezone=True), nullable=True)


class AuditLogger:
    """Centralized audit logging service"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.audit")
    
    async def log_event(
        self,
        event_type: str,
        event_category: str,
        event_action: str,
        tenant_id: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        meta_data: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        duration_ms: Optional[float] = None,
        sensitive_data: bool = False,
        retention_days: int = 365,
        request: Optional[Request] = None
    ) -> str:
        """Log an audit event"""
        
        # Extract request details if provided
        method = None
        path = None
        user_agent = None
        ip_address = None
        
        if request:
            method = request.method
            path = str(request.url.path)
            user_agent = request.headers.get("user-agent")
            ip_address = self._get_client_ip(request)
        
        # Create audit event
        event = AuditEvent(
            tenant_id=tenant_id,
            user_id=user_id,
            session_id=session_id,
            event_type=event_type,
            event_category=event_category,
            event_action=event_action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=resource_name,
            method=method,
            path=path,
            user_agent=user_agent,
            ip_address=ip_address,
            duration_ms=duration_ms,
            request_data=self._sanitize_data(request_data) if request_data else None,
            response_data=self._sanitize_data(response_data) if response_data else None,
            meta_data=meta_data,
            success=success,
            error_code=error_code,
            error_message=error_message,
            sensitive_data=sensitive_data,
            retention_days=retention_days
        )
        
        # Save to database
        try:
            from app.core.db import SessionLocal, init_db
            
            # Ensure database is initialized
            if SessionLocal is None:
                self.logger.warning("SessionLocal is None, initializing database")
                init_db()
                from app.core.db import SessionLocal as RefreshedSessionLocal
                SessionLocal = RefreshedSessionLocal
            
            # Double check SessionLocal is available    
            if SessionLocal is not None:
                self.logger.debug(f"Creating database session with SessionLocal: {SessionLocal}")
                db = SessionLocal()
                if db is not None:
                    try:
                        db.add(event)
                        db.commit()
                        db.refresh(event)
                        event_id = str(event.id)
                    finally:
                        db.close()
                else:
                    raise Exception(f"Database session creation failed: SessionLocal() returned {db}")
            else:
                raise Exception(f"Database not initialized: SessionLocal is {SessionLocal}")
        except Exception as e:
            self.logger.error(f"Failed to save audit event: {e}")
            event_id = "unknown"
        
        # Log to structured logger
        log_data = {
            "event_id": event_id,
            "event_type": event_type,
            "event_category": event_category,
            "event_action": event_action,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "success": success,
            "duration_ms": duration_ms
        }
        
        if success:
            self.logger.info("Audit event", extra={"audit": log_data})
        else:
            log_data.update({
                "error_code": error_code,
                "error_message": error_message
            })
            self.logger.warning("Audit event - error", extra={"audit": log_data})
        
        return event_id
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request"""
        # Check for forwarded headers first
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to client host
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return "unknown"
    
    def _sanitize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive data from logged data"""
        if not data:
            return data
        
        sanitized = data.copy()
        sensitive_keys = {
            "password", "secret", "token", "key", "authorization",
            "private_key", "client_secret", "api_key", "access_token"
        }
        
        def _sanitize_recursive(obj):
            if isinstance(obj, dict):
                return {
                    k: "[REDACTED]" if any(sens in k.lower() for sens in sensitive_keys)
                    else _sanitize_recursive(v)
                    for k, v in obj.items()
                }
            elif isinstance(obj, list):
                return [_sanitize_recursive(item) for item in obj]
            else:
                return obj
        
        return _sanitize_recursive(sanitized)


class MetricsCollector:
    """Performance metrics collection service"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.metrics")
        self._system_info = self._get_system_info()
    
    async def record_metric(
        self,
        metric_name: str,
        metric_type: str,
        metric_category: str,
        value: float,
        tenant_id: str,
        labels: Optional[Dict[str, str]] = None,
        tags: Optional[Dict[str, str]] = None,
        count: Optional[int] = None,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
        avg_value: Optional[float] = None,
        window_start: Optional[datetime] = None,
        window_end: Optional[datetime] = None
    ) -> str:
        """Record a performance metric"""
        
        metric = PerformanceMetric(
            tenant_id=tenant_id,
            metric_name=metric_name,
            metric_type=metric_type,
            metric_category=metric_category,
            value=value,
            count=count,
            min_value=min_value,
            max_value=max_value,
            avg_value=avg_value,
            labels=labels,
            tags=tags,
            window_start=window_start,
            window_end=window_end
        )
        
        # Save to database
        try:
            from app.core.db import SessionLocal, init_db
            
            # Ensure database is initialized
            if SessionLocal is None:
                init_db()
                
            # Double check SessionLocal is available
            if SessionLocal is not None:
                db = SessionLocal()
                if db is not None:
                    try:
                        db.add(metric)
                        db.commit()
                        db.refresh(metric)
                        metric_id = str(metric.id)
                    finally:
                        db.close()
                else:
                    raise Exception("Database session creation failed")
            else:
                raise Exception("Database not initialized")
        except Exception as e:
            self.logger.error(f"Failed to save metric: {e}")
            metric_id = "unknown"
        
        # Log to structured logger
        log_data = {
            "metric_id": metric_id,
            "metric_name": metric_name,
            "metric_type": metric_type,
            "metric_category": metric_category,
            "value": value,
            "tenant_id": tenant_id,
            "labels": labels,
            "tags": tags
        }
        
        self.logger.info("Metric recorded", extra={"metric": log_data})
        return metric_id
    
    async def record_timer(
        self,
        metric_name: str,
        duration_ms: float,
        tenant_id: str,
        labels: Optional[Dict[str, str]] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """Record a timing metric"""
        return await self.record_metric(
            metric_name=metric_name,
            metric_type="timer",
            metric_category="performance",
            value=duration_ms,
            tenant_id=tenant_id,
            labels=labels,
            tags=tags
        )
    
    async def record_counter(
        self,
        metric_name: str,
        count: int,
        tenant_id: str,
        labels: Optional[Dict[str, str]] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """Record a counter metric"""
        return await self.record_metric(
            metric_name=metric_name,
            metric_type="counter",
            metric_category="usage",
            value=float(count),
            tenant_id=tenant_id,
            labels=labels,
            tags=tags,
            count=count
        )
    
    async def record_gauge(
        self,
        metric_name: str,
        value: float,
        tenant_id: str,
        labels: Optional[Dict[str, str]] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """Record a gauge metric"""
        return await self.record_metric(
            metric_name=metric_name,
            metric_type="gauge",
            metric_category="system",
            value=value,
            tenant_id=tenant_id,
            labels=labels,
            tags=tags
        )
    
    async def collect_system_metrics(self, tenant_id: str = "system") -> List[str]:
        """Collect system performance metrics"""
        metric_ids = []
        
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            metric_ids.append(await self.record_gauge(
                "system_cpu_percent",
                cpu_percent,
                tenant_id,
                labels={"type": "usage"}
            ))
            
            # Memory metrics
            memory = psutil.virtual_memory()
            metric_ids.append(await self.record_gauge(
                "system_memory_percent",
                memory.percent,
                tenant_id,
                labels={"type": "usage"}
            ))
            
            metric_ids.append(await self.record_gauge(
                "system_memory_bytes",
                float(memory.used),
                tenant_id,
                labels={"type": "used"}
            ))
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            metric_ids.append(await self.record_gauge(
                "system_disk_percent",
                (disk.used / disk.total) * 100,
                tenant_id,
                labels={"type": "usage", "mount": "/"}
            ))
            
            # Network metrics
            net_io = psutil.net_io_counters()
            metric_ids.append(await self.record_gauge(
                "system_network_bytes",
                float(net_io.bytes_sent),
                tenant_id,
                labels={"type": "sent"}
            ))
            
            metric_ids.append(await self.record_gauge(
                "system_network_bytes",
                float(net_io.bytes_recv),
                tenant_id,
                labels={"type": "received"}
            ))
            
        except Exception as e:
            self.logger.error(f"Failed to collect system metrics: {e}")
        
        return metric_ids
    
    def _get_system_info(self) -> Dict[str, Any]:
        """Get static system information"""
        try:
            return {
                "cpu_count": psutil.cpu_count(),
                "cpu_count_logical": psutil.cpu_count(logical=True),
                "memory_total": psutil.virtual_memory().total,
                "disk_total": psutil.disk_usage('/').total,
                "boot_time": psutil.boot_time()
            }
        except Exception:
            return {}


class TelemetryMiddleware:
    """Middleware for automatic request/response telemetry"""
    
    def __init__(self, audit_logger: AuditLogger, metrics_collector: MetricsCollector):
        self.audit_logger = audit_logger
        self.metrics_collector = metrics_collector
        self.logger = get_logger(f"{__name__}.middleware")
    
    async def __call__(self, request: Request, call_next):
        """Process request with telemetry collection"""
        start_time = time.time()
        
        # Skip health checks and static assets
        if self._should_skip_telemetry(request):
            return await call_next(request)
        
        # Extract context
        tenant_id = self._get_tenant_id(request)
        user_id = self._get_user_id(request)
        session_id = self._get_session_id(request)
        
        # Process request
        response = None
        error = None
        
        try:
            response = await call_next(request)
        except Exception as e:
            error = e
            # Create error response
            from fastapi.responses import JSONResponse
            response = JSONResponse(
                status_code=500,
                content={"error": "Internal server error"}
            )
        
        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000
        
        # Log audit event
        try:
            await self.audit_logger.log_event(
                event_type="http_request",
                event_category="api",
                event_action=f"{request.method} {request.url.path}",
                tenant_id=tenant_id,
                user_id=user_id,
                session_id=session_id,
                duration_ms=duration_ms,
                success=error is None and response.status_code < 400,
                error_code=str(response.status_code) if response.status_code >= 400 else None,
                error_message=str(error) if error else None,
                request=request,
                meta_data={
                    "status_code": response.status_code,
                    "response_size": len(response.body) if hasattr(response, "body") else 0
                }
            )
        except Exception as e:
            self.logger.error(f"Failed to log audit event: {e}")
        
        # Record metrics
        try:
            await self.metrics_collector.record_timer(
                "http_request_duration",
                duration_ms,
                tenant_id,
                labels={
                    "method": request.method,
                    "path": request.url.path,
                    "status": str(response.status_code)
                }
            )
            
            await self.metrics_collector.record_counter(
                "http_requests_total",
                1,
                tenant_id,
                labels={
                    "method": request.method,
                    "path": request.url.path,
                    "status": str(response.status_code)
                }
            )
        except Exception as e:
            self.logger.error(f"Failed to record metrics: {e}")
        
        return response
    
    def _should_skip_telemetry(self, request: Request) -> bool:
        """Check if telemetry should be skipped for this request"""
        skip_paths = {"/health", "/metrics", "/favicon.ico"}
        return request.url.path in skip_paths
    
    def _get_tenant_id(self, request: Request) -> str:
        """Extract tenant ID from request"""
        # Try header first
        tenant_id = request.headers.get("x-tenant-id")
        if tenant_id:
            return tenant_id
        
        # Try from JWT token if available
        if hasattr(request.state, "tenant_id"):
            return request.state.tenant_id
        
        return "unknown"
    
    def _get_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from request"""
        if hasattr(request.state, "user_id"):
            return request.state.user_id
        return None
    
    def _get_session_id(self, request: Request) -> Optional[str]:
        """Extract session ID from request"""
        # Try from JWT token if available
        if hasattr(request.state, "session_id"):
            return request.state.session_id
        
        # Try from header
        return request.headers.get("x-session-id")


# Context managers for audit logging
@contextmanager
def audit_context(
    event_type: str,
    event_category: str,
    event_action: str,
    tenant_id: str,
    audit_logger: AuditLogger,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    resource_name: Optional[str] = None,
    request: Optional[Request] = None
):
    """Context manager for audit logging with automatic timing"""
    start_time = time.time()
    success = True
    error_code = None
    error_message = None
    
    try:
        yield
    except Exception as e:
        success = False
        error_code = type(e).__name__
        error_message = str(e)
        raise
    finally:
        duration_ms = (time.time() - start_time) * 1000
        
        try:
            # Note: This should be called in an async context
            # For now, we'll use synchronous logging
            pass
        except Exception as e:
            logger.error(f"Failed to log audit event in context: {e}")


# Decorators for audit logging
def audit_operation(
    event_type: str,
    event_category: str,
    event_action: str,
    resource_type: Optional[str] = None
):
    """Decorator for audit logging operations"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract audit logger from DI container or create new one
            audit_logger = AuditLogger()
            
            # Try to extract context from function arguments
            tenant_id = kwargs.get("tenant_id", "unknown")
            user_id = kwargs.get("user_id")
            session_id = kwargs.get("session_id")
            resource_id = kwargs.get("resource_id") or kwargs.get("id")
            
            with audit_context(
                event_type=event_type,
                event_category=event_category,
                event_action=event_action,
                tenant_id=tenant_id,
                audit_logger=audit_logger,
                user_id=user_id,
                session_id=session_id,
                resource_type=resource_type,
                resource_id=str(resource_id) if resource_id else None
            ):
                return await func(*args, **kwargs)
        
        return wrapper
    return decorator


# Global instances
audit_logger = AuditLogger()
metrics_collector = MetricsCollector()
telemetry_middleware = TelemetryMiddleware(audit_logger, metrics_collector)