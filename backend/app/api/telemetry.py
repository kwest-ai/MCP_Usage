"""
Telemetry and Monitoring API Endpoints

Provides endpoints for querying audit logs, performance metrics,
and system health status.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func, and_, or_, desc
from pydantic import BaseModel, Field

from app.core.db import get_db
from app.security.auth import get_current_user, require_permissions
from app.core.telemetry import AuditEvent, PerformanceMetric, metrics_collector
from app.schemas.base import PaginatedResponse

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


class AuditEventResponse(BaseModel):
    """Audit event response model"""
    id: str
    tenant_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    event_type: str
    event_category: str
    event_action: str
    
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    
    method: Optional[str] = None
    path: Optional[str] = None
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
    
    timestamp: datetime
    duration_ms: Optional[float] = None
    
    request_data: Optional[Dict[str, Any]] = None
    response_data: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    
    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    
    sensitive_data: bool
    retention_days: int


class MetricResponse(BaseModel):
    """Performance metric response model"""
    id: str
    tenant_id: str
    
    metric_name: str
    metric_type: str
    metric_category: str
    
    value: float
    count: Optional[int] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    avg_value: Optional[float] = None
    
    labels: Optional[Dict[str, str]] = None
    tags: Optional[Dict[str, str]] = None
    
    timestamp: datetime
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None


class SystemHealthResponse(BaseModel):
    """System health status response"""
    status: str
    timestamp: datetime
    uptime_seconds: float
    
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    
    active_connections: int
    active_jobs: int
    queue_size: int
    
    database_status: str
    redis_status: str
    storage_status: str
    
    recent_errors: int
    error_rate: float


class AuditSummaryResponse(BaseModel):
    """Audit summary statistics"""
    total_events: int
    success_rate: float
    avg_duration_ms: float
    
    event_types: Dict[str, int]
    event_categories: Dict[str, int]
    hourly_distribution: List[Dict[str, Any]]
    
    top_users: List[Dict[str, Any]]
    top_resources: List[Dict[str, Any]]
    error_summary: List[Dict[str, Any]]


@router.get("/audit-events", response_model=PaginatedResponse[AuditEventResponse])
async def list_audit_events(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tenant_id: Optional[str] = Query(None, description="Filter by tenant ID"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    event_category: Optional[str] = Query(None, description="Filter by event category"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    resource_id: Optional[str] = Query(None, description="Filter by resource ID"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    start_time: Optional[datetime] = Query(None, description="Start time filter"),
    end_time: Optional[datetime] = Query(None, description="End time filter"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=1000, description="Items per page")
):
    """List audit events with filtering and pagination"""
    
    # Permission check
    await require_permissions(current_user, ["audit:read"])
    
    # Build query
    query = select(AuditEvent)
    
    # Apply filters
    filters = []
    
    # Tenant isolation
    user_tenant_id = current_user.get("tenant_id")
    if user_tenant_id:
        filters.append(AuditEvent.tenant_id == user_tenant_id)
    elif tenant_id:
        filters.append(AuditEvent.tenant_id == tenant_id)
    
    if user_id:
        filters.append(AuditEvent.user_id == user_id)
    if event_type:
        filters.append(AuditEvent.event_type == event_type)
    if event_category:
        filters.append(AuditEvent.event_category == event_category)
    if resource_type:
        filters.append(AuditEvent.resource_type == resource_type)
    if resource_id:
        filters.append(AuditEvent.resource_id == resource_id)
    if success is not None:
        filters.append(AuditEvent.success == success)
    if start_time:
        filters.append(AuditEvent.timestamp >= start_time)
    if end_time:
        filters.append(AuditEvent.timestamp <= end_time)
    
    if filters:
        query = query.where(and_(*filters))
    
    # Apply ordering
    query = query.order_by(desc(AuditEvent.timestamp))
    
    # Get total count
    count_query = select(func.count(AuditEvent.id))
    if filters:
        count_query = count_query.where(and_(*filters))
    
    result = await db.execute(count_query)
    total = result.scalar()
    
    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    # Execute query
    result = await db.execute(query)
    events = result.scalars().all()
    
    # Convert to response models
    items = [
        AuditEventResponse(
            id=str(event.id),
            tenant_id=event.tenant_id,
            user_id=event.user_id,
            session_id=event.session_id,
            event_type=event.event_type,
            event_category=event.event_category,
            event_action=event.event_action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            resource_name=event.resource_name,
            method=event.method,
            path=event.path,
            user_agent=event.user_agent,
            ip_address=event.ip_address,
            timestamp=event.timestamp,
            duration_ms=event.duration_ms,
            request_data=event.request_data,
            response_data=event.response_data,
            metadata=event.metadata,
            success=event.success,
            error_code=event.error_code,
            error_message=event.error_message,
            sensitive_data=event.sensitive_data,
            retention_days=event.retention_days
        )
        for event in events
    ]
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        pages=(total + limit - 1) // limit
    )


@router.get("/audit-events/{event_id}", response_model=AuditEventResponse)
async def get_audit_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific audit event by ID"""
    
    # Permission check
    await require_permissions(current_user, ["audit:read"])
    
    # Query event
    query = select(AuditEvent).where(AuditEvent.id == event_id)
    
    # Add tenant filter if applicable
    user_tenant_id = current_user.get("tenant_id")
    if user_tenant_id:
        query = query.where(AuditEvent.tenant_id == user_tenant_id)
    
    result = await db.execute(query)
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit event not found"
        )
    
    return AuditEventResponse(
        id=str(event.id),
        tenant_id=event.tenant_id,
        user_id=event.user_id,
        session_id=event.session_id,
        event_type=event.event_type,
        event_category=event.event_category,
        event_action=event.event_action,
        resource_type=event.resource_type,
        resource_id=event.resource_id,
        resource_name=event.resource_name,
        method=event.method,
        path=event.path,
        user_agent=event.user_agent,
        ip_address=event.ip_address,
        timestamp=event.timestamp,
        duration_ms=event.duration_ms,
        request_data=event.request_data,
        response_data=event.response_data,
        metadata=event.metadata,
        success=event.success,
        error_code=event.error_code,
        error_message=event.error_message,
        sensitive_data=event.sensitive_data,
        retention_days=event.retention_days
    )


@router.get("/audit-summary", response_model=AuditSummaryResponse)
async def get_audit_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tenant_id: Optional[str] = Query(None, description="Filter by tenant ID"),
    start_time: Optional[datetime] = Query(None, description="Start time filter"),
    end_time: Optional[datetime] = Query(None, description="End time filter")
):
    """Get audit events summary statistics"""
    
    # Permission check
    await require_permissions(current_user, ["audit:read"])
    
    # Default time range to last 24 hours
    if not start_time:
        start_time = datetime.utcnow() - timedelta(days=1)
    if not end_time:
        end_time = datetime.utcnow()
    
    # Build base filters
    filters = [
        AuditEvent.timestamp >= start_time,
        AuditEvent.timestamp <= end_time
    ]
    
    # Tenant isolation
    user_tenant_id = current_user.get("tenant_id")
    if user_tenant_id:
        filters.append(AuditEvent.tenant_id == user_tenant_id)
    elif tenant_id:
        filters.append(AuditEvent.tenant_id == tenant_id)
    
    # Total events and success rate
    total_query = select(func.count(AuditEvent.id)).where(and_(*filters))
    success_query = select(func.count(AuditEvent.id)).where(
        and_(*filters, AuditEvent.success == True)
    )
    avg_duration_query = select(func.avg(AuditEvent.duration_ms)).where(
        and_(*filters, AuditEvent.duration_ms.isnot(None))
    )
    
    total_result = await db.execute(total_query)
    success_result = await db.execute(success_query)
    duration_result = await db.execute(avg_duration_query)
    
    total_events = total_result.scalar() or 0
    successful_events = success_result.scalar() or 0
    avg_duration = duration_result.scalar() or 0.0
    
    success_rate = successful_events / total_events if total_events > 0 else 0.0
    
    # Event types distribution
    event_types_query = select(
        AuditEvent.event_type,
        func.count(AuditEvent.id).label("count")
    ).where(and_(*filters)).group_by(AuditEvent.event_type)
    
    event_types_result = await db.execute(event_types_query)
    event_types = {row.event_type: row.count for row in event_types_result}
    
    # Event categories distribution
    event_categories_query = select(
        AuditEvent.event_category,
        func.count(AuditEvent.id).label("count")
    ).where(and_(*filters)).group_by(AuditEvent.event_category)
    
    event_categories_result = await db.execute(event_categories_query)
    event_categories = {row.event_category: row.count for row in event_categories_result}
    
    # Hourly distribution
    hourly_query = select(
        func.date_trunc('hour', AuditEvent.timestamp).label('hour'),
        func.count(AuditEvent.id).label('count')
    ).where(and_(*filters)).group_by(
        func.date_trunc('hour', AuditEvent.timestamp)
    ).order_by(func.date_trunc('hour', AuditEvent.timestamp))
    
    hourly_result = await db.execute(hourly_query)
    hourly_distribution = [
        {"hour": row.hour.isoformat(), "count": row.count}
        for row in hourly_result
    ]
    
    # Top users
    top_users_query = select(
        AuditEvent.user_id,
        func.count(AuditEvent.id).label("count")
    ).where(
        and_(*filters, AuditEvent.user_id.isnot(None))
    ).group_by(AuditEvent.user_id).order_by(
        desc(func.count(AuditEvent.id))
    ).limit(10)
    
    top_users_result = await db.execute(top_users_query)
    top_users = [
        {"user_id": row.user_id, "count": row.count}
        for row in top_users_result
    ]
    
    # Top resources
    top_resources_query = select(
        AuditEvent.resource_type,
        AuditEvent.resource_id,
        func.count(AuditEvent.id).label("count")
    ).where(
        and_(*filters, AuditEvent.resource_type.isnot(None))
    ).group_by(
        AuditEvent.resource_type, AuditEvent.resource_id
    ).order_by(
        desc(func.count(AuditEvent.id))
    ).limit(10)
    
    top_resources_result = await db.execute(top_resources_query)
    top_resources = [
        {
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "count": row.count
        }
        for row in top_resources_result
    ]
    
    # Error summary
    error_summary_query = select(
        AuditEvent.error_code,
        func.count(AuditEvent.id).label("count")
    ).where(
        and_(*filters, AuditEvent.success == False, AuditEvent.error_code.isnot(None))
    ).group_by(AuditEvent.error_code).order_by(
        desc(func.count(AuditEvent.id))
    ).limit(10)
    
    error_summary_result = await db.execute(error_summary_query)
    error_summary = [
        {"error_code": row.error_code, "count": row.count}
        for row in error_summary_result
    ]
    
    return AuditSummaryResponse(
        total_events=total_events,
        success_rate=success_rate,
        avg_duration_ms=avg_duration,
        event_types=event_types,
        event_categories=event_categories,
        hourly_distribution=hourly_distribution,
        top_users=top_users,
        top_resources=top_resources,
        error_summary=error_summary
    )


@router.get("/metrics", response_model=PaginatedResponse[MetricResponse])
async def list_metrics(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    tenant_id: Optional[str] = Query(None, description="Filter by tenant ID"),
    metric_name: Optional[str] = Query(None, description="Filter by metric name"),
    metric_type: Optional[str] = Query(None, description="Filter by metric type"),
    metric_category: Optional[str] = Query(None, description="Filter by metric category"),
    start_time: Optional[datetime] = Query(None, description="Start time filter"),
    end_time: Optional[datetime] = Query(None, description="End time filter"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=1000, description="Items per page")
):
    """List performance metrics with filtering and pagination"""
    
    # Permission check
    await require_permissions(current_user, ["metrics:read"])
    
    # Build query
    query = select(PerformanceMetric)
    
    # Apply filters
    filters = []
    
    # Tenant isolation
    user_tenant_id = current_user.get("tenant_id")
    if user_tenant_id:
        filters.append(PerformanceMetric.tenant_id == user_tenant_id)
    elif tenant_id:
        filters.append(PerformanceMetric.tenant_id == tenant_id)
    
    if metric_name:
        filters.append(PerformanceMetric.metric_name == metric_name)
    if metric_type:
        filters.append(PerformanceMetric.metric_type == metric_type)
    if metric_category:
        filters.append(PerformanceMetric.metric_category == metric_category)
    if start_time:
        filters.append(PerformanceMetric.timestamp >= start_time)
    if end_time:
        filters.append(PerformanceMetric.timestamp <= end_time)
    
    if filters:
        query = query.where(and_(*filters))
    
    # Apply ordering
    query = query.order_by(desc(PerformanceMetric.timestamp))
    
    # Get total count
    count_query = select(func.count(PerformanceMetric.id))
    if filters:
        count_query = count_query.where(and_(*filters))
    
    result = await db.execute(count_query)
    total = result.scalar()
    
    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    # Execute query
    result = await db.execute(query)
    metrics = result.scalars().all()
    
    # Convert to response models
    items = [
        MetricResponse(
            id=str(metric.id),
            tenant_id=metric.tenant_id,
            metric_name=metric.metric_name,
            metric_type=metric.metric_type,
            metric_category=metric.metric_category,
            value=metric.value,
            count=metric.count,
            min_value=metric.min_value,
            max_value=metric.max_value,
            avg_value=metric.avg_value,
            labels=metric.labels,
            tags=metric.tags,
            timestamp=metric.timestamp,
            window_start=metric.window_start,
            window_end=metric.window_end
        )
        for metric in metrics
    ]
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        limit=limit,
        pages=(total + limit - 1) // limit
    )


@router.get("/health", response_model=SystemHealthResponse)
async def get_system_health(
    current_user: dict = Depends(get_current_user)
):
    """Get system health status and metrics"""
    
    # Permission check
    await require_permissions(current_user, ["system:read"])
    
    # Collect current system metrics
    import psutil
    import time
    from datetime import datetime
    
    # CPU and memory
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # System uptime
    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time
    
    # Placeholder values for service-specific metrics
    # In a real implementation, these would check actual service status
    active_connections = 10  # Check from connection pool
    active_jobs = 5  # Check from RQ
    queue_size = 15  # Check from Redis
    
    database_status = "healthy"  # Ping database
    redis_status = "healthy"  # Ping Redis
    storage_status = "healthy"  # Check MinIO
    
    recent_errors = 0  # Count from last hour
    error_rate = 0.0  # Calculate from recent events
    
    return SystemHealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
        uptime_seconds=uptime_seconds,
        cpu_percent=cpu_percent,
        memory_percent=memory.percent,
        disk_percent=(disk.used / disk.total) * 100,
        active_connections=active_connections,
        active_jobs=active_jobs,
        queue_size=queue_size,
        database_status=database_status,
        redis_status=redis_status,
        storage_status=storage_status,
        recent_errors=recent_errors,
        error_rate=error_rate
    )


@router.post("/metrics/collect")
async def collect_system_metrics(
    current_user: dict = Depends(get_current_user)
):
    """Manually trigger system metrics collection"""
    
    # Permission check
    await require_permissions(current_user, ["metrics:write"])
    
    # Collect metrics
    tenant_id = current_user.get("tenant_id", "system")
    metric_ids = await metrics_collector.collect_system_metrics(tenant_id)
    
    return {
        "message": "System metrics collected",
        "metrics_collected": len(metric_ids),
        "metric_ids": metric_ids
    }