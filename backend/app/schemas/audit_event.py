"""
AuditEvent schema for execution traceability.
Defines audit events for complete test execution tracking.
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from datetime import datetime


class AuditEvent(BaseModel):
    """Audit event for test execution tracking."""
    schema: str = Field(
        default="audit_event@1",
        description="Schema version for compatibility"
    )
    run_id: str = Field(
        description="ID of the test run this event belongs to"
    )
    kind: str = Field(
        description="Type of audit event (e.g., step.started, step.completed, step.failed)"
    )
    payload: Dict[str, Any] = Field(
        description="Event-specific data payload"
    )
    timestamp: Optional[datetime] = Field(
        default=None,
        description="Event timestamp (ISO format)"
    )

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "schema": "audit_event@1",
                    "run_id": "01H8RUNEXAMPLE456",
                    "kind": "step.started",
                    "payload": {
                        "step_index": 0,
                        "tool": "navigate",
                        "args": {"url": "https://app.example.com/login"}
                    },
                    "timestamp": "2025-09-17T12:10:11Z"
                },
                {
                    "schema": "audit_event@1",
                    "run_id": "01H8RUNEXAMPLE456",
                    "kind": "step.completed",
                    "payload": {
                        "step_index": 0,
                        "tool": "navigate",
                        "status": "ok",
                        "duration_ms": 842
                    },
                    "timestamp": "2025-09-17T12:10:12Z"
                },
                {
                    "schema": "audit_event@1",
                    "run_id": "01H8RUNEXAMPLE456",
                    "kind": "artifact.created",
                    "payload": {
                        "artifact_id": "01H8ARTIFACTEXAMPLE",
                        "kind": "screenshot",
                        "step_index": 1,
                        "uri": "s3://qa-artifacts/screenshots/step_1.png",
                        "size_bytes": 45123
                    },
                    "timestamp": "2025-09-17T12:10:15Z"
                }
            ]
        }