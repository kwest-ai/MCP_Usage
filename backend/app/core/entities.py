"""
Domain entities for the QA test execution system.
These represent the core business objects without persistence concerns.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Optional
from uuid import UUID


class TestMode(str, Enum):
    """Test specification modes."""
    MANUAL = "manual"
    SCENARIO = "scenario" 
    COMPILED = "compiled"


class RunStatus(str, Enum):
    """Test run execution status."""
    QUEUED = "queued"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    CANCELED = "canceled"


class ArtifactKind(str, Enum):
    """Types of artifacts that can be collected."""
    SCREENSHOT = "screenshot"
    TRACE = "trace"
    HAR = "har"
    ARIA = "aria"
    PDF = "pdf"
    LOG = "log"


@dataclass
class Tenant:
    """Tenant entity for multi-tenancy."""
    id: UUID
    name: str


@dataclass
class Project:
    """Project entity grouping related tests."""
    id: UUID
    tenant_id: UUID
    name: str


@dataclass
class TestSpec:
    """Test specification entity."""
    id: UUID
    project_id: UUID
    name: str
    mode: TestMode
    plan_json: Dict[str, Any]  # CompiledPlan as JSON
    tags: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None


@dataclass
class BrowserConfig:
    """Browser configuration for test execution."""
    family: str  # chromium, firefox, webkit
    version: Optional[str] = None
    viewport: str = "1280x800"
    locale: str = "en-US"


@dataclass
class Run:
    """Test run entity."""
    id: UUID
    test_id: UUID
    status: RunStatus
    browser_matrix: List[BrowserConfig]
    env_json: Dict[str, str]
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    error: Optional[str] = None


@dataclass
class RunArtifact:
    """Artifact collected during test execution."""
    id: UUID
    run_id: UUID
    kind: ArtifactKind
    uri: str  # S3 URI or presigned URL
    sha256: str
    size_bytes: Optional[int] = None
    step_index: Optional[int] = None
    created_at: Optional[datetime] = None


@dataclass
class AuditEvent:
    """Audit event for complete execution traceability."""
    id: UUID
    run_id: UUID
    kind: str  # step.started, step.completed, step.failed, artifact.created
    payload: Dict[str, Any]
    ts: Optional[datetime] = None