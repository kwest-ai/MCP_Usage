"""
Enhanced test specification API endpoints with AI-powered validation.
Handles CRUD operations for test specifications with intelligent analysis.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Query, status, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from uuid import UUID

from app.core.db import get_db
from app.security.auth import get_current_user, get_tenant_id, AuthenticatedUser
from app.core.models import TestSpecModel, ProjectModel
from app.schemas.run_models import (
    CreateTestRequest, CreateTestResponse, TestSpecResponse
)
from app.security.auth import AuthenticatedUser, validate_tenant_scope
from app.telemetry.logging import get_logger
from app.utils.ids import generate_ulid, is_valid_id
from app.ai.agents import TestValidationAgent, TestGenerationAgent

logger = get_logger(__name__)

router = APIRouter(prefix="/tests", tags=["tests"])

# Initialize AI agents
validation_agent = TestValidationAgent()
generation_agent = TestGenerationAgent()


@router.post("/", response_model=CreateTestResponse, status_code=status.HTTP_201_CREATED)
async def create_test(
    request: CreateTestRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user),
    validate_with_ai: bool = Query(True, description="Enable AI validation of the test plan")
):
    """
    Create a new test specification with optional AI validation.
    
    Creates a test specification with the provided plan and metadata.
    If AI validation is enabled, the test plan will be analyzed for potential issues.
    """
    logger.info("Creating test specification with AI validation",
               user_id=user.user_id,
               project_id=request.project_id,
               test_name=request.name,
               ai_validation=validate_with_ai)
    
    try:
        # Validate project exists and user has access
        project = db.query(ProjectModel).filter(
            ProjectModel.id == request.project_id
        ).first()
        
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Validate tenant access
        validate_tenant_scope(project.tenant_id, user)
        
        # AI validation if enabled
        ai_analysis = None
        if validate_with_ai:
            try:
                ai_analysis = await validation_agent.validate_test_plan(
                    request.plan, 
                    request.name
                )
                
                # Log AI insights
                logger.info("AI validation completed",
                           test_name=request.name,
                           overall_score=ai_analysis.get("overall_score", 0),
                           issues_count=len(ai_analysis.get("issues", [])))
                
                # Check for critical issues that should block creation
                critical_issues = [
                    issue for issue in ai_analysis.get("issues", [])
                    if issue.get("severity") == "critical"
                ]
                
                if critical_issues:
                    logger.warning("Critical issues found in test plan",
                                 test_name=request.name,
                                 critical_issues=critical_issues)
                    # Still create the test but warn the user
                    
            except Exception as ai_error:
                logger.warning("AI validation failed, proceeding without validation",
                             test_name=request.name,
                             error=str(ai_error))
        
        # Create test specification
        test_spec = TestSpecModel(
            project_id=request.project_id,
            name=request.name,
            mode=request.mode,
            plan_json=request.plan.model_dump(),
            tags=request.tags
        )
        
        db.add(test_spec)
        db.commit()
        db.refresh(test_spec)
        
        # Schedule background tasks for additional AI analysis
        if validate_with_ai and ai_analysis:
            background_tasks.add_task(
                log_test_insights,
                str(test_spec.id),
                request.name,
                ai_analysis
            )
        
        logger.info("Test specification created successfully",
                   test_id=test_spec.id,
                   project_id=request.project_id,
                   user_id=user.user_id)
        
        response = CreateTestResponse(id=str(test_spec.id))
        
        # Include AI analysis in response if available
        if ai_analysis:
            response.ai_analysis = ai_analysis
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create test specification",
                    user_id=user.user_id,
                    error=str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create test specification"
        )


@router.get("/{test_id}", response_model=TestSpecResponse)
async def get_test(
    test_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """Get a test specification by ID."""
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    test_spec = db.query(TestSpecModel).options(
        joinedload(TestSpecModel.project)
    ).filter(TestSpecModel.id == test_id).first()
    
    if not test_spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test specification not found"
        )
    
    # Validate tenant access
    validate_tenant_scope(test_spec.project.tenant_id, user)
    
    return TestSpecResponse.from_orm(test_spec)


@router.get("/", response_model=List[TestSpecResponse])
async def list_tests(
    project_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """List test specifications with filtering and pagination."""
    query = db.query(TestSpecModel).options(
        joinedload(TestSpecModel.project)
    ).join(ProjectModel).filter(ProjectModel.tenant_id == user.tenant_id)
    
    # Apply filters
    if project_id:
        query = query.filter(TestSpecModel.project_id == project_id)
    
    # Apply pagination and order by created_at desc
    tests = query.order_by(TestSpecModel.created_at.desc()).offset(skip).limit(limit).all()
    
    return [TestSpecResponse.from_orm(test) for test in tests]


@router.post("/{test_id}/suggestions")
async def get_test_suggestions(
    test_id: str,
    context: Optional[str] = Query(None, description="Additional context about the application"),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get AI-powered suggestions for additional test scenarios based on an existing test.
    """
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    test_spec = db.query(TestSpecModel).options(
        joinedload(TestSpecModel.project)
    ).filter(TestSpecModel.id == test_id).first()
    
    if not test_spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test specification not found"
        )
    
    # Validate tenant access
    validate_tenant_scope(test_spec.project.tenant_id, user)
    
    try:
        # Convert JSON back to CompiledPlan for AI analysis
        from app.schemas.compiled_plan import CompiledPlan
        test_plan = CompiledPlan(**test_spec.plan_json)
        
        suggestions = await generation_agent.suggest_additional_tests(
            test_plan,
            test_spec.name,
            context
        )
        
        logger.info("AI test suggestions generated",
                   test_id=test_id,
                   suggestions_count=len(suggestions))
        
        return {
            "test_id": test_id,
            "test_name": test_spec.name,
            "suggestions": suggestions,
            "context_used": context or "No additional context provided"
        }
        
    except Exception as e:
        logger.error("Failed to generate test suggestions",
                    test_id=test_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate test suggestions"
        )


@router.post("/{test_id}/validate")
async def validate_test_plan(
    test_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Run AI validation on an existing test plan.
    """
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    test_spec = db.query(TestSpecModel).options(
        joinedload(TestSpecModel.project)
    ).filter(TestSpecModel.id == test_id).first()
    
    if not test_spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test specification not found"
        )
    
    # Validate tenant access
    validate_tenant_scope(test_spec.project.tenant_id, user)
    
    try:
        # Convert JSON back to CompiledPlan for AI analysis
        from app.schemas.compiled_plan import CompiledPlan
        test_plan = CompiledPlan(**test_spec.plan_json)
        
        analysis = await validation_agent.validate_test_plan(test_plan, test_spec.name)
        
        logger.info("AI validation completed for existing test",
                   test_id=test_id,
                   overall_score=analysis.get("overall_score", 0))
        
        return {
            "test_id": test_id,
            "test_name": test_spec.name,
            "validation_results": analysis,
            "timestamp": "2025-09-20T03:10:00Z"
        }
        
    except Exception as e:
        logger.error("Failed to validate test plan",
                    test_id=test_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate test plan"
        )


async def log_test_insights(test_id: str, test_name: str, ai_analysis: Dict[str, Any]):
    """Background task to log detailed AI insights."""
    logger.info("AI Test Analysis Complete",
               test_id=test_id,
               test_name=test_name,
               analysis=ai_analysis)