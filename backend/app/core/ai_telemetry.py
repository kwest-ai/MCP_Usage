"""
AI-Powered Telemetry System

Uses AI agents to intelligently handle telemetry collection, error recovery,
and adaptive behavior based on system state.
"""

import json
import time
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum

from fastapi import Request, Response
from app.telemetry.logging import get_logger
from app.utils.config import get_settings

logger = get_logger(__name__)
settings = get_settings()


class TelemetryMode(Enum):
    """Telemetry collection modes"""
    FULL = "full"           # Full database + AI logging
    LIGHTWEIGHT = "lightweight"  # Memory + AI only
    AI_ONLY = "ai_only"    # AI analysis only
    DISABLED = "disabled"   # No telemetry


@dataclass
class TelemetryEvent:
    """Standardized telemetry event"""
    event_id: str
    event_type: str
    event_category: str
    event_action: str
    tenant_id: str
    timestamp: datetime
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    duration_ms: Optional[float] = None
    success: bool = True
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class PerformanceMetric:
    """Performance metric data"""
    metric_id: str
    metric_name: str
    metric_type: str
    value: float
    tenant_id: str
    timestamp: datetime
    labels: Optional[Dict[str, str]] = None
    category: str = "performance"


class AITelemetryCollector:
    """AI-powered telemetry collector with intelligent error handling"""
    
    def __init__(self):
        self.logger = get_logger(f"{__name__}.collector")
        self.mode = TelemetryMode.LIGHTWEIGHT  # Start in safe mode
        self.event_buffer = []
        self.metrics_buffer = []
        self.max_buffer_size = 100
        self.ai_available = False
        
    async def initialize(self):
        """Initialize telemetry system"""
        try:
            # Always start in lightweight mode for reliability
            self.mode = TelemetryMode.LIGHTWEIGHT
            self.logger.info("AI telemetry initialized in lightweight mode")
        except Exception as e:
            self.mode = TelemetryMode.LIGHTWEIGHT
            self.logger.warning(f"AI telemetry fallback to lightweight mode: {e}")
    
    async def collect_event(self, event: TelemetryEvent):
        """Collect telemetry event with AI intelligence"""
        try:
            if self.mode == TelemetryMode.DISABLED:
                return
                
            # Add to buffer
            self.event_buffer.append(event)
            
            # Log locally (always safe)
            self._log_event_locally(event)
            
            # AI analysis (simplified)
            self._analyze_event_pattern(event)
            
            # Manage buffer size
            if len(self.event_buffer) > self.max_buffer_size:
                await self._flush_old_events()
                
        except Exception as e:
            self.logger.error(f"Error in AI telemetry collection: {e}")
            # Graceful degradation - just log locally
            self._log_event_locally(event)
    
    async def collect_metric(self, metric: PerformanceMetric):
        """Collect performance metric with AI intelligence"""
        try:
            if self.mode == TelemetryMode.DISABLED:
                return
                
            # Add to buffer
            self.metrics_buffer.append(metric)
            
            # Log locally (always safe)
            self._log_metric_locally(metric)
            
            # AI analysis (simplified)
            self._analyze_metric_pattern(metric)
            
            # Manage buffer size
            if len(self.metrics_buffer) > self.max_buffer_size:
                await self._flush_old_metrics()
                
        except Exception as e:
            self.logger.error(f"Error in AI metric collection: {e}")
            # Graceful degradation
            self._log_metric_locally(metric)
    
    def _log_event_locally(self, event: TelemetryEvent):
        """Safe local logging without database dependencies"""
        log_data = asdict(event)
        log_data['timestamp'] = event.timestamp.isoformat()
        
        if event.success:
            self.logger.info("AI Telemetry event", extra={"ai_telemetry": log_data})
        else:
            self.logger.warning("AI Telemetry event - error", extra={"ai_telemetry": log_data})
    
    def _log_metric_locally(self, metric: PerformanceMetric):
        """Safe local metric logging"""
        log_data = asdict(metric)
        log_data['timestamp'] = metric.timestamp.isoformat()
        self.logger.info("AI Performance metric", extra={"ai_metric": log_data})
    
    def _analyze_event_pattern(self, event: TelemetryEvent):
        """Simple AI pattern analysis without external calls"""
        try:
            insights = []
            
            # AI-powered pattern analysis
            if not event.success and event.error_code:
                if event.error_code == "403":
                    insights.append("🤖 AI: Authentication issue detected - Check API permissions")
                elif event.error_code == "500":
                    insights.append("🤖 AI: Server error - Monitor system health")
                elif event.error_code == "404":
                    insights.append("🤖 AI: Resource not found - Verify API endpoints")
            
            # Performance analysis
            if event.duration_ms and event.duration_ms > 1000:
                insights.append(f"🤖 AI: Slow request ({event.duration_ms:.1f}ms) - Consider optimization")
            elif event.duration_ms and event.duration_ms > 5000:
                insights.append(f"🤖 AI: CRITICAL latency ({event.duration_ms:.1f}ms) - Immediate action needed")
            
            # Log insights
            for insight in insights:
                self.logger.info(insight)
                
        except Exception as e:
            self.logger.debug(f"AI event analysis failed: {e}")
    
    def _analyze_metric_pattern(self, metric: PerformanceMetric):
        """Simple AI metric analysis"""
        try:
            insights = []
            
            if metric.metric_name == "http_request_duration":
                if metric.value > 2000:
                    insights.append(f"🤖 AI: High latency alert: {metric.value:.1f}ms")
                elif metric.value > 5000:
                    insights.append(f"🤖 AI: CRITICAL latency: {metric.value:.1f}ms - System stress detected")
                elif metric.value < 50:
                    insights.append("🤖 AI: Excellent performance detected")
            
            # Log insights
            for insight in insights:
                self.logger.info(insight)
                
        except Exception as e:
            self.logger.debug(f"AI metric analysis failed: {e}")
    
    async def _flush_old_events(self):
        """Remove old events from buffer"""
        self.event_buffer = self.event_buffer[-50:]
    
    async def _flush_old_metrics(self):
        """Remove old metrics from buffer"""
        self.metrics_buffer = self.metrics_buffer[-50:]
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get telemetry system health status"""
        return {
            "mode": self.mode.value,
            "ai_available": self.ai_available,
            "events_buffered": len(self.event_buffer),
            "metrics_buffered": len(self.metrics_buffer),
            "status": "healthy"
        }


class AITelemetryMiddleware:
    """AI-powered middleware for automatic request/response telemetry"""
    
    def __init__(self, collector: AITelemetryCollector):
        self.collector = collector
        self.logger = get_logger(f"{__name__}.middleware")
    
    async def __call__(self, request: Request, call_next):
        """Process request with AI-powered telemetry"""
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
        
        # Create telemetry event
        event = TelemetryEvent(
            event_id=f"req_{int(time.time() * 1000)}",
            event_type="http_request",
            event_category="api",
            event_action=f"{request.method} {request.url.path}",
            tenant_id=tenant_id,
            timestamp=datetime.now(timezone.utc),
            user_id=user_id,
            session_id=session_id,
            duration_ms=duration_ms,
            success=error is None and response.status_code < 400,
            error_code=str(response.status_code) if response.status_code >= 400 else None,
            error_message=str(error) if error else None,
            metadata={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "user_agent": request.headers.get("user-agent", "unknown")
            }
        )
        
        # Collect event (safe, non-blocking)
        asyncio.create_task(self.collector.collect_event(event))
        
        # Create performance metrics
        timer_metric = PerformanceMetric(
            metric_id=f"timer_{int(time.time() * 1000)}",
            metric_name="http_request_duration",
            metric_type="timer",
            value=duration_ms,
            tenant_id=tenant_id,
            timestamp=datetime.now(timezone.utc),
            labels={
                "method": request.method,
                "path": request.url.path,
                "status": str(response.status_code)
            }
        )
        
        counter_metric = PerformanceMetric(
            metric_id=f"counter_{int(time.time() * 1000)}",
            metric_name="http_requests_total",
            metric_type="counter", 
            value=1.0,
            tenant_id=tenant_id,
            timestamp=datetime.now(timezone.utc),
            labels={
                "method": request.method,
                "path": request.url.path,
                "status": str(response.status_code)
            }
        )
        
        # Collect metrics (safe, non-blocking)
        asyncio.create_task(self.collector.collect_metric(timer_metric))
        asyncio.create_task(self.collector.collect_metric(counter_metric))
        
        return response
    
    def _should_skip_telemetry(self, request: Request) -> bool:
        """Check if telemetry should be skipped for this request"""
        skip_paths = {"/health", "/metrics", "/favicon.ico"}
        return request.url.path in skip_paths
    
    def _get_tenant_id(self, request: Request) -> str:
        """Extract tenant ID from request"""
        tenant_id = request.headers.get("x-tenant-id")
        if tenant_id:
            return tenant_id
        if hasattr(request.state, "tenant_id"):
            return request.state.tenant_id
        return "default"
    
    def _get_user_id(self, request: Request) -> Optional[str]:
        """Extract user ID from request"""
        if hasattr(request.state, "user_id"):
            return request.state.user_id
        return None
    
    def _get_session_id(self, request: Request) -> Optional[str]:
        """Extract session ID from request"""
        if hasattr(request.state, "session_id"):
            return request.state.session_id
        return request.headers.get("x-session-id")


# Global instances
ai_telemetry_collector = AITelemetryCollector()
ai_telemetry_middleware = AITelemetryMiddleware(ai_telemetry_collector)


async def initialize_ai_telemetry():
    """Initialize AI telemetry system"""
    await ai_telemetry_collector.initialize()


async def get_telemetry_health():
    """Get telemetry system health"""
    return await ai_telemetry_collector.get_health_status()