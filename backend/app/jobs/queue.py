"""
Job queue management using RQ (Redis Queue).
Provides job enqueueing and worker management.
"""

import redis
from rq import Queue, Connection
from typing import Optional, Any

from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

# Global instances
_redis_conn: Optional[redis.Redis] = None
_queue: Optional[Queue] = None


def get_redis_connection() -> redis.Redis:
    """Get Redis connection singleton."""
    global _redis_conn
    if _redis_conn is None:
        settings = get_settings()
        logger.info("Connecting to Redis", url=settings.redis_url)
        _redis_conn = redis.from_url(
            settings.redis_url,
            decode_responses=False,  # Keep binary for RQ compatibility
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True
        )
        # Test connection
        _redis_conn.ping()
        logger.info("Redis connection established")
    return _redis_conn


def get_queue(name: str = "default") -> Queue:
    """Get RQ queue instance."""
    global _queue
    if _queue is None:
        redis_conn = get_redis_connection()
        _queue = Queue(name, connection=redis_conn)
        logger.info("Queue initialized", queue_name=name)
    return _queue


def enqueue_job(
    func: Any,
    *args,
    job_timeout: str = "10m",
    result_ttl: str = "1h",
    failure_ttl: str = "24h",
    **kwargs
) -> str:
    """
    Enqueue a job for background execution.
    
    Args:
        func: Function to execute
        *args: Function arguments
        job_timeout: Job execution timeout
        result_ttl: How long to keep successful job results
        failure_ttl: How long to keep failed job results
        **kwargs: Function keyword arguments
        
    Returns:
        Job ID string
    """
    queue = get_queue()
    
    job = queue.enqueue(
        func,
        *args,
        job_timeout=job_timeout,
        result_ttl=result_ttl,
        failure_ttl=failure_ttl,
        **kwargs
    )
    
    logger.info("Job enqueued",
               job_id=job.id,
               func_name=func.__name__ if hasattr(func, '__name__') else str(func),
               queue=queue.name)
    
    return job.id


def get_job_status(job_id: str) -> dict:
    """
    Get job status information.
    
    Args:
        job_id: Job ID to check
        
    Returns:
        Dict with job status information
    """
    from rq import job
    
    redis_conn = get_redis_connection()
    
    try:
        rq_job = job.Job.fetch(job_id, connection=redis_conn)
        
        return {
            "id": rq_job.id,
            "status": rq_job.get_status(),
            "created_at": rq_job.created_at.isoformat() if rq_job.created_at else None,
            "started_at": rq_job.started_at.isoformat() if rq_job.started_at else None,
            "ended_at": rq_job.ended_at.isoformat() if rq_job.ended_at else None,
            "result": rq_job.result,
            "exc_info": rq_job.exc_info,
            "meta": rq_job.meta
        }
    except Exception as e:
        logger.warning("Failed to fetch job status", job_id=job_id, error=str(e))
        return {"id": job_id, "status": "unknown", "error": str(e)}


# Event publishing for real-time updates

def publish_event(channel: str, event_data: dict) -> None:
    """
    Publish an event to Redis pub/sub channel.
    
    Args:
        channel: Redis channel name
        event_data: Event data to publish
    """
    import json
    
    redis_conn = get_redis_connection()
    
    try:
        message = json.dumps(event_data)
        redis_conn.publish(channel, message)
        
        logger.debug("Event published",
                    channel=channel,
                    event_type=event_data.get('event', 'unknown'))
    except Exception as e:
        logger.error("Failed to publish event",
                    channel=channel,
                    error=str(e))


def subscribe_to_events(channel: str):
    """
    Subscribe to Redis pub/sub channel for events.
    
    Args:
        channel: Redis channel name
        
    Yields:
        Event data dictionaries
    """
    import json
    
    redis_conn = get_redis_connection()
    pubsub = redis_conn.pubsub()
    
    try:
        pubsub.subscribe(channel)
        logger.info("Subscribed to events", channel=channel)
        
        for message in pubsub.listen():
            if message['type'] == 'message':
                try:
                    event_data = json.loads(message['data'])
                    yield event_data
                except json.JSONDecodeError as e:
                    logger.warning("Failed to decode event message",
                                 channel=channel,
                                 error=str(e))
    except Exception as e:
        logger.error("Error in event subscription",
                    channel=channel,
                    error=str(e))
    finally:
        pubsub.close()


# Health check functions

def check_redis_health() -> dict:
    """Check Redis connection health."""
    try:
        redis_conn = get_redis_connection()
        redis_conn.ping()
        
        # Get some basic info
        info = redis_conn.info()
        
        return {
            "status": "healthy",
            "redis_version": info.get("redis_version"),
            "connected_clients": info.get("connected_clients"),
            "used_memory_human": info.get("used_memory_human")
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


def check_queue_health() -> dict:
    """Check RQ queue health."""
    try:
        queue = get_queue()
        
        return {
            "status": "healthy",
            "queue_length": len(queue),
            "failed_job_count": queue.failed_job_registry.count,
            "deferred_job_count": queue.deferred_job_registry.count,
            "started_job_count": queue.started_job_registry.count
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }