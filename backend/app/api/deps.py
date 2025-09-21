from typing import Union, TYPE_CHECKING
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.security.auth import get_current_user, get_tenant_id, AuthenticatedUser
from app.runner.artifacts import get_artifact_storage, ArtifactStorage
from app.jobs.queue import get_queue

# Type hint for queue - will be RQ Queue if available, otherwise a mock
QueueType = Union[object, "Queue"]

try:
    from rq import Queue
except ImportError:
    # For development without RQ installed
    class Queue:
        pass


# Database dependencies
DatabaseSession = Depends(get_db)


# Authentication dependencies
CurrentUser = Depends(get_current_user)
CurrentTenantId = Depends(get_tenant_id)


# Service dependencies
def get_artifact_service() -> ArtifactStorage:
    """Get artifact storage service."""
    return get_artifact_storage()


def get_job_queue() -> QueueType:
    """Get RQ job queue."""
    return get_queue()


ArtifactService = Depends(get_artifact_service)
JobQueue = Depends(get_job_queue)