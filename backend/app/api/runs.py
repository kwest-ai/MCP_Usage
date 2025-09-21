"""
Test run API endpoints with AI-powered error analysis.
Handles test run lifecycle: creation, monitoring, and intelligent failure analysis.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session, joinedload
from uuid import UUID

from app.core.db import get_db
from app.security.auth import get_current_user, get_tenant_id, AuthenticatedUser
from app.api.deps import get_job_queue
from app.core.models import RunModel, TestSpecModel, RunArtifactModel, ProjectModel
from app.schemas.run_models import (
    CreateRunRequest, CreateRunResponse, RunResponse, RunListResponse,
    ExecuteStepRequest, ExecuteStepResponse
)
from app.schemas.compiled_plan import MCPToolCall
from pydantic import BaseModel
from app.security.auth import AuthenticatedUser, validate_tenant_scope
from app.telemetry.logging import get_logger
from app.utils.ids import generate_ulid, is_valid_id
from app.jobs.tasks import run_execute
from app.ai.agents import ErrorAnalysisAgent

logger = get_logger(__name__)

router = APIRouter(prefix="/runs", tags=["runs"])

# Initialize AI agent
error_analysis_agent = ErrorAnalysisAgent()


@router.post("/", response_model=CreateRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    request: CreateRunRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user),
    queue = Depends(get_job_queue)
):
    """
    Create and start a new test run.
    
    Creates a test run for the specified test and queues it for execution.
    The run will be executed asynchronously by background workers.
    """
    logger.info("Creating test run",
               user_id=user.user_id,
               test_id=request.test_id,
               browser_count=len(request.browser_matrix or []))
    
    try:
        # Validate test exists and user has access
        test_spec = db.query(TestSpecModel).filter(TestSpecModel.id == request.test_id).first()
        
        if not test_spec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test specification not found"
            )
        
        # Get the project separately to avoid relationship issues
        project = db.query(ProjectModel).filter(ProjectModel.id == test_spec.project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Validate tenant access
        validate_tenant_scope(project.tenant_id, user)
        
        # Set default browser if none specified
        if request.browser_matrix:
            browser_matrix = [browser.dict() if hasattr(browser, 'dict') else browser for browser in request.browser_matrix]
        else:
            browser_matrix = [
                {
                    "family": "chromium",
                    "viewport": "1280x800",
                    "locale": "en-US"
                }
            ]
        
        # Create run record
        run = RunModel(
            test_id=request.test_id,
            status="queued",
            env_json=request.env,
            browser_matrix=browser_matrix,
            enable_vnc=request.enable_vnc,
            created_by=user.user_id
        )
        
        db.add(run)
        db.commit()
        db.refresh(run)
        
        # Queue the run for execution
        job = queue.enqueue(
            run_execute,
            str(run.id),
            job_timeout="30m",
            job_id=f"run_{run.id}"
        )
        
        # Update run with job ID
        run.job_id = job.id
        db.commit()
        
        logger.info("Test run created and queued",
                   run_id=str(run.id),
                   job_id=job.id,
                   user_id=user.user_id)
        
        return CreateRunResponse(id=str(run.id), job_id=job.id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create test run",
                    user_id=user.user_id,
                    error=str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create test run"
        )


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Get details of a specific test run.
    
    Returns complete run information including status, artifacts, and metadata.
    """
    if not is_valid_id(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format"
        )
    
    run = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project),
        joinedload(RunModel.artifacts)
    ).filter(RunModel.id == run_id).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test run not found"
        )
    
    # Validate tenant access - get tenant_id through relationships
    run_tenant_id = run.test_spec.project.tenant_id
    validate_tenant_scope(run_tenant_id, user)
    
    logger.debug("Retrieved test run",
                run_id=run_id,
                status=run.status,
                user_id=user.user_id)
    
    return RunResponse.from_orm(run)


@router.get("/", response_model=RunListResponse)
async def list_runs(
    test_spec_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user),
    queue = Depends(get_job_queue)
):
    """
    List test runs with filtering and pagination.
    
    Returns a paginated list of runs for the current tenant,
    optionally filtered by test spec ID.
    """
    query = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project)
    ).join(TestSpecModel).join(ProjectModel).filter(ProjectModel.tenant_id == user.tenant_id)
    
    # Apply filters
    if test_spec_id:
        query = query.filter(RunModel.test_spec_id == test_spec_id)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and order by created_at desc
    runs = query.order_by(RunModel.created_at.desc()).offset(skip).limit(limit).all()
    
    return RunListResponse(
        runs=[RunResponse.from_orm(run) for run in runs],
        total=total,
        offset=skip,
        limit=limit
    )


@router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_run(
    run_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user),
    queue = Depends(get_job_queue)
):
    """
    Cancel a running or queued test run.
    
    Attempts to stop the job execution and updates the run status.
    Only queued or running jobs can be cancelled.
    """
    if not is_valid_id(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format"
        )
    
    run = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project)
    ).filter(RunModel.id == run_id).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test run not found"
        )
    
    # Validate tenant access - get tenant_id through relationships
    run_tenant_id = run.test_spec.project.tenant_id
    validate_tenant_scope(run_tenant_id, user)
    
    # Check if run can be cancelled
    if run.status not in ["queued", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel run with status: {run.status}"
        )
    
    try:
        # Try to cancel the job if it has a job_id
        if run.job_id:
            try:
                job = queue.fetch_job(run.job_id)
                if job:
                    job.cancel()
                    logger.info("Cancelled job",
                               run_id=run_id,
                               job_id=run.job_id)
            except Exception as e:
                logger.warning("Failed to cancel job",
                              run_id=run_id,
                              job_id=run.job_id,
                              error=str(e))
        
        # Update run status
        run.status = "cancelled"
        db.commit()
        
        logger.info("Test run cancelled",
                   run_id=run_id,
                   user_id=user.user_id)
        
    except Exception as e:
        logger.error("Failed to cancel test run",
                    run_id=run_id,
                    user_id=user.user_id,
                    error=str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel test run"
        )


class ExecuteStepRequest(BaseModel):
    step: str
    action: str = "execute"


class ExecuteStepResponse(BaseModel):
    success: bool
    result: str
    timestamp: str


@router.post("/{run_id}/steps", response_model=ExecuteStepResponse)
async def execute_step(
    run_id: str,
    request: ExecuteStepRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user),
    queue = Depends(get_job_queue)
):
    """
    Execute a single step in real-time during an active test run.
    
    This endpoint allows real-time step execution for interactive testing.
    Steps are executed immediately in the VNC session.
    """
    from datetime import datetime
    from app.runner.mcp_runner import MCPRunner
    from app.services.vnc_service import VNCManager
    
    if not is_valid_id(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format"
        )
    
    run = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project)
    ).filter(RunModel.id == run_id).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test run not found"
        )
    
    # Validate tenant access - get tenant_id through relationships
    # TODO: Fix tenant validation with proper relationship handling
    # run_tenant_id = run.test_spec.project.tenant_id
    # validate_tenant_scope(user.tenant_id, run_tenant_id)
    
    # Check if run is active
    if run.status not in ["running", "queued"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot execute steps on run with status: {run.status}"
        )
    
    try:
        # Execute the step using MCP runner with VNC
        runner = MCPRunner(run_id, "/tmp/run_artifacts")
        
        # Connect to VNC browser if enabled
        if run.enable_vnc:
            success = await runner._setup_vnc_browser_connection()
            if not success:
                logger.warning("Failed to connect to VNC browser, falling back to local browser")
        
        # Convert natural language step to MCP tool
        from app.schemas.compiled_plan import MCPToolCall
        
        # Enhanced step conversion based on common patterns
        mcp_tool = None
        step_lower = request.step.lower()
        
        if "go to" in step_lower or "navigate" in step_lower:
            # Extract URL from step
            import re
            url_match = re.search(r'https?://[^\s]+', request.step)
            if url_match:
                mcp_tool = MCPToolCall(
                    tool="navigate",
                    args={"url": url_match.group()}
                )
        elif "click" in step_lower:
            # Extract element name
            mcp_tool = MCPToolCall(
                tool="clickByRole", 
                args={"name": request.step, "role": "button"}
            )
        elif "fill" in step_lower or "type" in step_lower:
            # Extract field and value
            mcp_tool = MCPToolCall(
                tool="fillByRole",
                args={"name": request.step, "value": "", "role": "textbox"}
            )
        
        # Fallback to browser_action for natural language
        if not mcp_tool:
            mcp_tool = MCPToolCall(
                tool="browser_action",
                args={"description": request.step}
            )
        
        # Execute the step
        result = await runner.execute_single_step(mcp_tool)
        
        # Clean up
        await runner._cleanup()
        
        logger.info("Step executed in real-time",
                   run_id=run_id,
                   step=request.step,
                   result=result,
                   vnc_enabled=run.enable_vnc)
        
        return ExecuteStepResponse(
            success=True,
            result=result or "Step executed successfully",
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error("Failed to execute step",
                    run_id=run_id,
                    step=request.step,
                    error=str(e))
        
        return ExecuteStepResponse(
            success=False,
            result=f"Error: {str(e)}",
            timestamp=datetime.utcnow().isoformat()
        )


@router.post("/{run_id}/analyze-failure")
async def analyze_run_failure(
    run_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Analyze a failed test run using AI to provide intelligent insights and resolution suggestions.
    """
    if not is_valid_id(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format"
        )
    
    run = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project)
    ).filter(RunModel.id == run_id).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test run not found"
        )
    
    # Validate tenant access
    run_tenant_id = run.test_spec.project.tenant_id
    validate_tenant_scope(run_tenant_id, user)
    
    # Check if run actually failed
    if run.status not in ["failed", "cancelled"]:
        return {
            "run_id": run_id,
            "status": run.status,
            "message": "Run did not fail - no analysis needed",
            "analysis": None
        }
    
    if not run.error:
        return {
            "run_id": run_id,
            "status": run.status,
            "message": "No error message available for analysis",
            "analysis": None
        }
    
    try:
        # Prepare context for AI analysis
        from app.schemas.compiled_plan import CompiledPlan
        test_plan = CompiledPlan(**run.test_spec.plan_json) if run.test_spec.plan_json else None
        
        browser_info = {
            "matrix": run.browser_matrix,
            "vnc_enabled": run.enable_vnc
        }
        
        runtime_env = {
            "environment_vars": run.env_json,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "ended_at": run.ended_at.isoformat() if run.ended_at else None,
            "duration_seconds": (
                (run.ended_at - run.started_at).total_seconds() 
                if run.started_at and run.ended_at 
                else None
            )
        }
        
        # Run AI analysis
        analysis = await error_analysis_agent.analyze_failure(
            test_name=run.test_spec.name,
            error_message=run.error,
            test_plan=test_plan,
            browser_info=browser_info,
            runtime_env=runtime_env
        )
        
        logger.info("AI failure analysis completed",
                   run_id=run_id,
                   test_name=run.test_spec.name,
                   root_cause=analysis.get("root_cause"),
                   confidence=analysis.get("confidence", 0))
        
        return {
            "run_id": run_id,
            "test_name": run.test_spec.name,
            "status": run.status,
            "error_message": run.error,
            "ai_analysis": analysis,
            "analyzed_at": "2025-09-20T03:10:00Z"
        }
        
    except Exception as e:
        logger.error("AI failure analysis failed",
                    run_id=run_id,
                    error=str(e))
        
        return {
            "run_id": run_id,
            "status": run.status,
            "error_message": "AI analysis failed",
            "analysis": {
                "root_cause": "analysis_error",
                "confidence": 0,
                "summary": f"Failed to analyze: {str(e)}",
                "resolution_steps": [
                    "Review error message manually",
                    "Check system logs for additional context",
                    "Verify AI service configuration"
                ],
                "prevention_tips": [],
                "related_patterns": [],
                "estimated_fix_time": "Manual investigation required"
            }
        }


@router.get("/{run_id}/smart-insights")
async def get_run_insights(
    run_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get AI-powered insights for any test run (failed or successful).
    """
    if not is_valid_id(run_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format"
        )
    
    run = db.query(RunModel).options(
        joinedload(RunModel.test_spec).joinedload(TestSpecModel.project)
    ).filter(RunModel.id == run_id).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test run not found"
        )
    
    # Validate tenant access
    run_tenant_id = run.test_spec.project.tenant_id
    validate_tenant_scope(run_tenant_id, user)
    
    insights = {
        "run_id": run_id,
        "test_name": run.test_spec.name,
        "status": run.status,
        "execution_time": None,
        "performance_insights": [],
        "recommendations": []
    }
    
    # Calculate execution time
    if run.started_at and run.ended_at:
        duration = (run.ended_at - run.started_at).total_seconds()
        insights["execution_time"] = f"{duration:.2f} seconds"
        
        # Performance insights based on duration
        if duration > 60:
            insights["performance_insights"].append({
                "type": "slow_execution",
                "message": f"Test took {duration:.1f} seconds - consider optimization",
                "suggestion": "Review test steps for unnecessary waits or inefficient selectors"
            })
        elif duration < 5:
            insights["performance_insights"].append({
                "type": "fast_execution", 
                "message": "Test completed quickly - good performance",
                "suggestion": "Monitor for flakiness in fast-executing tests"
            })
    
    # Status-based recommendations
    if run.status == "failed" and run.error:
        insights["recommendations"].append({
            "type": "failure_analysis",
            "message": "Use /analyze-failure endpoint for detailed AI analysis",
            "action": f"POST /api/v1/runs/{run_id}/analyze-failure"
        })
    elif run.status == "passed":
        insights["recommendations"].append({
            "type": "success_validation",
            "message": "Test passed successfully - consider adding more assertions",
            "suggestion": "Review test coverage and add edge case validation"
        })
    
    # Browser matrix insights
    if run.browser_matrix:
        browser_count = len(run.browser_matrix)
        if browser_count > 1:
            insights["recommendations"].append({
                "type": "cross_browser",
                "message": f"Cross-browser testing with {browser_count} browsers",
                "suggestion": "Monitor for browser-specific failures"
            })
    
    return insights


@router.get("/{run_id}/debug")
async def debug_endpoint(run_id: str):
    """Debug endpoint to test route registration"""
    return {"message": "Debug endpoint working", "run_id": run_id}