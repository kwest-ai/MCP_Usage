"""
Event streaming and Server-Sent Events (SSE) implementation.
Provides real-time updates during test execution using Redis pub/sub.
"""

import json
import asyncio
from datetime import datetime
from typing import Dict, Any, AsyncGenerator, Optional, TYPE_CHECKING
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.api.deps import DatabaseSession, CurrentUser
from app.core.models import RunModel, TestSpecModel, ProjectModel
from app.security.auth import AuthenticatedUser, validate_tenant_scope, get_current_user_sse
from app.telemetry.logging import get_logger
from app.utils.config import get_settings

if TYPE_CHECKING:
    try:
        import redis.asyncio as redis
    except ImportError:
        redis = None
else:
    try:
        import redis.asyncio as redis
    except ImportError:
        # Fallback for development
        redis = None

logger = get_logger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


class EventStreamer:
    """
    Manages event streaming for test runs using Redis pub/sub.
    
    Publishes events during test execution and streams them to clients
    via Server-Sent Events (SSE).
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._redis_client: Optional[Any] = None
    
    async def get_redis_client(self) -> Any:
        """Get or create Redis client for pub/sub."""
        if not self._redis_client:
            if not redis:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Redis not available"
                )
            
            self._redis_client = redis.from_url(
                self.settings.redis_url,
                decode_responses=True
            )
        
        return self._redis_client
    
    async def publish_event(self, run_id: str, event_type: str, data: Dict[str, Any]):
        """
        Publish an event for a specific run.
        
        Args:
            run_id: Test run identifier
            event_type: Type of event (step.started, step.completed, etc.)
            data: Event payload
        """
        try:
            redis_client = await self.get_redis_client()
            
            event = {
                "event": event_type,
                "run_id": run_id,
                "data": data,
                "timestamp": data.get("timestamp")
            }
            
            channel = f"run:{run_id}:events"
            await redis_client.publish(channel, json.dumps(event))
            
            logger.debug("Published event",
                        run_id=run_id,
                        event_type=event_type,
                        channel=channel)
            
        except Exception as e:
            logger.error("Failed to publish event",
                        run_id=run_id,
                        event_type=event_type,
                        error=str(e))
    
    async def subscribe_to_run(self, run_id: str) -> AsyncGenerator[str, None]:
        """
        Subscribe to events for a specific run.
        
        Args:
            run_id: Test run identifier
            
        Yields:
            SSE-formatted event strings
        """
        try:
            redis_client = await self.get_redis_client()
            pubsub = redis_client.pubsub()
            
            channel = f"run:{run_id}:events"
            await pubsub.subscribe(channel)
            
            logger.info("Subscribed to run events",
                       run_id=run_id,
                       channel=channel)
            
            # Send initial connection event
            yield self._format_sse_event("connected", {
                "run_id": run_id,
                "message": "Connected to event stream"
            })
            
            try:
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        try:
                            event_data = json.loads(message["data"])
                            event_type = event_data.get("event", "unknown")
                            
                            # Format as SSE
                            sse_data = self._format_sse_event(event_type, event_data)
                            yield sse_data
                            
                        except json.JSONDecodeError as e:
                            logger.warning("Invalid event JSON",
                                          run_id=run_id,
                                          error=str(e))
                            continue
                            
                    elif message["type"] == "subscribe":
                        logger.debug("Subscription confirmed",
                                   run_id=run_id,
                                   channel=message["channel"])
            
            finally:
                await pubsub.unsubscribe(channel)
                await pubsub.close()
                
        except Exception as e:
            logger.error("Event subscription failed",
                        run_id=run_id,
                        error=str(e))
            
            # Send error event
            yield self._format_sse_event("error", {
                "run_id": run_id,
                "error": str(e)
            })
    
    def _format_sse_event(self, event_type: str, data: Dict[str, Any]) -> str:
        """Format data as Server-Sent Event."""
        return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
    
    async def close(self):
        """Close Redis connection."""
        if self._redis_client:
            await self._redis_client.close()


# Global event streamer instance
_event_streamer = EventStreamer()


def get_event_streamer() -> EventStreamer:
    """Get the global event streamer instance."""
    return _event_streamer


@router.get("/health")
async def events_health():
    """Simple health check for events router."""
    return {"status": "events_router_working"}


@router.get("/test-stream")
async def test_stream():
    """Test SSE endpoint to verify basic functionality."""
    async def event_generator():
        yield "data: {\"event\": \"test\", \"message\": \"SSE working\"}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )


@router.get("/runs/{run_id}/stream")
async def stream_run_events(
    run_id: str,
    user: AuthenticatedUser = Depends(get_current_user_sse)
):
    """
    Stream real-time events for a test run via Server-Sent Events.
    
    Development version with simplified implementation.
    """
    logger.info("SSE endpoint called", run_id=run_id, user_id=user.user_id)

    async def event_generator():
        """Generate SSE events for the run."""
        try:
            # Send initial connection event
            yield f"data: {json.dumps({'event': 'connected', 'run_id': run_id, 'timestamp': str(datetime.now())})}\n\n"
            
            # For development, send a few test events
            import asyncio
            for i in range(3):  # Send 3 test events
                await asyncio.sleep(1)
                yield f"data: {json.dumps({'event': 'heartbeat', 'run_id': run_id, 'count': i, 'timestamp': str(datetime.now())})}\n\n"
            
            # Send completion event
            yield f"data: {json.dumps({'event': 'stream_complete', 'run_id': run_id, 'timestamp': str(datetime.now())})}\n\n"
                
        except Exception as e:
            logger.error("Event stream error", run_id=run_id, error=str(e))
            yield f"data: {json.dumps({'event': 'error', 'run_id': run_id, 'error': str(e), 'timestamp': str(datetime.now())})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )


# Event publishing functions for use by the MCP runner

async def publish_step_started(run_id: str, step_index: int, tool: str, timestamp: str):
    """Publish step started event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="step.started",
        data={
            "step_index": step_index,
            "tool": tool,
            "timestamp": timestamp
        }
    )


async def publish_step_completed(
    run_id: str,
    step_index: int,
    tool: str,
    status: str,
    duration: float,
    timestamp: str
):
    """Publish step completed event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="step.completed",
        data={
            "step_index": step_index,
            "tool": tool,
            "status": status,
            "duration": duration,
            "timestamp": timestamp
        }
    )


async def publish_step_failed(
    run_id: str,
    step_index: int,
    tool: str,
    error: str,
    duration: float,
    timestamp: str
):
    """Publish step failed event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="step.failed",
        data={
            "step_index": step_index,
            "tool": tool,
            "error": error,
            "duration": duration,
            "timestamp": timestamp
        }
    )


async def publish_run_started(run_id: str, browser: Dict[str, Any], timestamp: str):
    """Publish run started event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="run.started",
        data={
            "browser": browser,
            "timestamp": timestamp
        }
    )


async def publish_run_completed(
    run_id: str,
    status: str,
    duration: float,
    steps_executed: int,
    timestamp: str
):
    """Publish run completed event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="run.completed",
        data={
            "status": status,
            "duration": duration,
            "steps_executed": steps_executed,
            "timestamp": timestamp
        }
    )


async def publish_artifact_created(
    run_id: str,
    artifact_id: str,
    artifact_kind: str,
    step_index: Optional[int],
    timestamp: str
):
    """Publish artifact created event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="artifact.created",
        data={
            "artifact_id": artifact_id,
            "kind": artifact_kind,
            "step_index": step_index,
            "timestamp": timestamp
        }
    )


async def publish_browser_action(
    run_id: str,
    action: str,
    details: Dict[str, Any],
    timestamp: str
):
    """Publish browser action event."""
    await _event_streamer.publish_event(
        run_id=run_id,
        event_type="browser.action",
        data={
            "action": action,
            "details": details,
            "timestamp": timestamp
        }
    )