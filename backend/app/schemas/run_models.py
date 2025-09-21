"""
Request and response models for the test execution API.
Defines all API contracts for creating and managing test runs.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Literal
from datetime import datetime
from uuid import UUID

from app.schemas.compiled_plan import CompiledPlan
from app.schemas.run_manifest import BrowserConf


# Test Spec Models

class CreateTestRequest(BaseModel):
    """Request to create a new test specification."""
    project_id: str = Field(description="ID of the project this test belongs to")
    name: str = Field(description="Human-readable test name")
    mode: Literal["manual", "scenario", "compiled"] = Field(description="Test execution mode")
    plan: CompiledPlan = Field(description="Test plan with steps and metadata")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")

    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "01H8PROJECT123",
                "name": "Login Flow Test",
                "mode": "compiled",
                "plan": {
                    "schema": "compiled_plan@1",
                    "steps": [
                        {"tool": "navigate", "args": {"url": "{{BASE_URL}}/login"}},
                        {"tool": "fillByRole", "args": {"role": "textbox", "name": "Email", "value": "{{EMAIL}}"}},
                        {"tool": "clickByRole", "args": {"role": "button", "name": "Log in"}}
                    ]
                },
                "tags": ["auth", "critical"]
            }
        }


class TestSpecResponse(BaseModel):
    """Response containing test specification details."""
    id: str = Field(description="Unique test specification ID")
    project_id: str = Field(description="Project ID")
    name: str = Field(description="Test name")
    mode: str = Field(description="Test execution mode")
    plan: CompiledPlan = Field(description="Test plan")
    tags: List[str] = Field(description="Test tags")
    created_at: datetime = Field(description="Creation timestamp")

    class Config:
        from_attributes = True


class CreateTestResponse(BaseModel):
    """Response after creating a test specification."""
    id: str = Field(description="ID of the created test")
    ai_analysis: Optional[Dict[str, Any]] = Field(
        None, 
        description="AI analysis results if validation was enabled"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "01H8TEST123456",
                "ai_analysis": {
                    "overall_score": 85,
                    "issues": [],
                    "suggestions": [
                        {
                            "category": "reliability",
                            "message": "Consider adding explicit waits"
                        }
                    ]
                }
            }
        }


# Run Models

class CreateRunRequest(BaseModel):
    """Request to start a new test run."""
    test_id: str = Field(description="ID of the test to run")
    env: Dict[str, str] = Field(description="Environment variables for test execution")
    browser_matrix: Optional[List[BrowserConf]] = Field(
        default=None,
        description="Browser configurations (defaults to Chromium if not specified)"
    )
    enable_vnc: bool = Field(
        default=False,
        description="Enable VNC streaming for live browser viewing"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "test_id": "01H8TEST123456",
                "env": {
                    "BASE_URL": "https://app.example.com",
                    "EMAIL": "test@example.com",
                    "PASSWORD": "secure123"
                },
                "browser_matrix": [
                    {
                        "family": "chromium",
                        "viewport": "1280x800",
                        "locale": "en-US"
                    }
                ],
                "enable_vnc": False
            }
        }


class CreateRunResponse(BaseModel):
    """Response after creating a test run."""
    id: str = Field(description="ID of the created run")
    job_id: str = Field(description="Background job ID")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "01H8RUN789012",
                "job_id": "run_01H8RUN789012"
            }
        }


class RunResponse(BaseModel):
    """Response containing run details."""
    id: str = Field(description="Run ID")
    test_id: str = Field(description="Test specification ID")
    status: Literal["queued", "running", "passed", "failed", "cancelled"] = Field(description="Current run status")
    browser_matrix: List[Dict[str, Any]] = Field(description="Browser configurations")
    env: Dict[str, str] = Field(description="Environment variables (sensitive values redacted)")
    started_at: Optional[datetime] = Field(description="Run start timestamp")
    ended_at: Optional[datetime] = Field(description="Run completion timestamp")
    error: Optional[str] = Field(description="Error message if run failed")
    created_at: datetime = Field(description="Creation timestamp")
    job_id: Optional[str] = Field(description="Background job ID")

    @classmethod
    def from_orm(cls, run_model):
        """Create RunResponse from database model with proper UUID conversion."""
        return cls(
            id=str(run_model.id),
            test_id=str(run_model.test_id),
            status=run_model.status,
            browser_matrix=run_model.browser_matrix or [],
            env=run_model.env_json or {},
            started_at=run_model.started_at,
            ended_at=run_model.ended_at,
            error=run_model.error,
            created_at=run_model.created_at,
            job_id=run_model.job_id
        )

    class Config:
        from_attributes = True


class RunListResponse(BaseModel):
    """Response containing paginated list of runs."""
    runs: List[RunResponse] = Field(description="List of runs")
    total: int = Field(description="Total number of runs matching filters")
    offset: int = Field(description="Number of runs skipped")
    limit: int = Field(description="Maximum number of runs returned")

    class Config:
        json_schema_extra = {
            "example": {
                "runs": [
                    {
                        "id": "01H8RUN789012",
                        "test_id": "01H8TEST123456",
                        "status": "passed",
                        "browser_matrix": [{"family": "chromium", "viewport": "1280x800"}],
                        "env": {"BASE_URL": "***"},
                        "started_at": "2025-09-17T12:05:00Z",
                        "ended_at": "2025-09-17T12:05:45Z",
                        "error": None,
                        "created_at": "2025-09-17T12:04:55Z",
                        "job_id": "run_01H8RUN789012"
                    }
                ],
                "total": 25,
                "offset": 0,
                "limit": 50
            }
        }


# VNC Models

class VNCTokenResponse(BaseModel):
    """Response containing VNC access token."""
    ws_url: str = Field(description="WebSocket URL for VNC connection")
    token: str = Field(description="Short-lived access token")
    expires_at: datetime = Field(description="Token expiration time")

    class Config:
        json_schema_extra = {
            "example": {
                "ws_url": "wss://api.example.com/vnc-proxy",
                "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "expires_at": "2025-09-17T12:25:11Z"
            }
        }


# Artifact Models

class ArtifactResponse(BaseModel):
    """Response containing artifact details."""
    id: str = Field(description="Artifact ID")
    run_id: str = Field(description="Run ID")
    kind: Literal["screenshot", "trace", "har", "aria", "pdf", "log"] = Field(description="Artifact type")
    uri: str = Field(description="Presigned URL to access the artifact")
    sha256: str = Field(description="SHA256 hash of the artifact")
    size_bytes: Optional[int] = Field(description="File size in bytes")
    step_index: Optional[int] = Field(description="Step index if artifact is step-specific")
    created_at: datetime = Field(description="Creation timestamp")

    class Config:
        from_attributes = True


class ArtifactListResponse(BaseModel):
    """Response containing list of run artifacts."""
    artifacts: List[ArtifactResponse] = Field(description="List of artifacts")

    class Config:
        json_schema_extra = {
            "example": {
                "artifacts": [
                    {
                        "id": "01H8ARTIFACT123",
                        "run_id": "01H8RUN789012",
                        "kind": "screenshot",
                        "uri": "https://artifacts.example.com/screenshot.png?X-Amz-Expires=600",
                        "sha256": "a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3",
                        "size_bytes": 45123,
                        "step_index": 1,
                        "created_at": "2025-09-17T12:10:15Z"
                    }
                ]
            }
        }


# SSE Event Models (for documentation)

class SSEEvent(BaseModel):
    """Server-Sent Event structure."""
    event: str = Field(description="Event type")
    run_id: str = Field(description="Run ID")
    data: Dict[str, Any] = Field(description="Event payload")

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "event": "step.started",
                    "run_id": "01H8RUN789012",
                    "data": {
                        "step_index": 1,
                        "tool": "fillByRole",
                        "ts": "2025-09-17T12:10:11Z"
                    }
                },
                {
                    "event": "step.completed",
                    "run_id": "01H8RUN789012",
                    "data": {
                        "step_index": 1,
                        "tool": "fillByRole",
                        "status": "ok",
                        "duration_ms": 342,
                        "ts": "2025-09-17T12:10:11Z"
                    }
                }
            ]
        }


# Error Models

class ErrorResponse(BaseModel):
    """Standard error response format."""
    detail: str = Field(description="Error message")
    type: str = Field(description="Error type")
    code: Optional[str] = Field(default=None, description="Error code")

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "detail": "Test not found",
                    "type": "not_found",
                    "code": "TEST_NOT_FOUND"
                },
                {
                    "detail": "Invalid test plan format",
                    "type": "validation_error",
                    "code": "INVALID_PLAN"
                }
            ]
        }


# Execute Step Models

class ExecuteStepRequest(BaseModel):
    """Request to execute a single step during an active test run."""
    step_data: Dict[str, Any] = Field(description="Step execution data including tool and arguments")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context for step execution")

    class Config:
        json_schema_extra = {
            "example": {
                "step_data": {
                    "tool": "click",
                    "args": {"selector": "#login-button"}
                },
                "context": {
                    "variables": {"BASE_URL": "https://example.com"}
                }
            }
        }


class ExecuteStepResponse(BaseModel):
    """Response from executing a single step."""
    success: bool = Field(description="Whether the step executed successfully")
    result: Dict[str, Any] = Field(description="Step execution results")
    error: Optional[str] = Field(default=None, description="Error message if step failed")
    artifacts: List[str] = Field(default_factory=list, description="URLs of artifacts generated during step")

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "result": {
                    "action": "click",
                    "element": "button#login",
                    "timestamp": "2024-01-15T10:30:00Z"
                },
                "artifacts": [
                    "/api/v1/artifacts/screenshot_after_click.png"
                ]
            }
        }