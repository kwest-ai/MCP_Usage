"""
Test specification API endpoints.
Handles CRUD operat        # Create test specification
        test_spec = TestSpecModel(
            project_id=request.project_id,
            name=request.name,
            mode=request.mode,
            plan_json=request.plan.model_dump(),
            tags=request.tags
        )test specifications.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, Query, status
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

logger = get_logger(__name__)

router = APIRouter(prefix="/tests", tags=["tests"])


@router.post("/", response_model=CreateTestResponse, status_code=status.HTTP_201_CREATED)
async def create_test(
    request: CreateTestRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Create a new test specification.
    
    Creates a test specification with the provided plan and metadata.
    The test will be associated with the specified project and tenant.
    """
    logger.info("Creating test specification",
               user_id=user.user_id,
               project_id=request.project_id,
               test_name=request.name)
    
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
        
        # Create test specification
        test_spec = TestSpecModel(
            project_id=request.project_id,
            name=request.name,
            mode=request.mode,
            plan_json=request.plan.dict(),
            tags=request.tags
        )
        
        db.add(test_spec)
        db.commit()
        db.refresh(test_spec)
        
        logger.info("Test specification created",
                   test_id=test_spec.id,
                   project_id=request.project_id,
                   user_id=user.user_id)
        
        return CreateTestResponse(id=str(test_spec.id))
        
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
    """
    Get a test specification by ID.
    
    Returns the complete test specification including the plan and metadata.
    """
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    logger.debug("Retrieving test specification",
                test_id=test_id,
                user_id=user.user_id)
    
    # Get test with project information for tenant validation
    test_spec = db.query(TestSpecModel).options(
        joinedload(TestSpecModel.project)
    ).filter(TestSpecModel.id == test_id).first()
    
    if not test_spec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test not found"
        )
    
    # Validate tenant access
    validate_tenant_scope(test_spec.project.tenant_id, user)
    
    # Convert plan_json back to CompiledPlan
    from app.schemas.compiled_plan import CompiledPlan
    plan = CompiledPlan(**test_spec.plan_json)
    
    response = TestSpecResponse(
        id=str(test_spec.id),
        project_id=str(test_spec.project_id),
        name=test_spec.name,
        mode=test_spec.mode,
        plan=plan,
        tags=test_spec.tags,
        created_at=test_spec.created_at
    )
    
    logger.debug("Test specification retrieved",
                test_id=test_id,
                user_id=user.user_id)
    
    return response


@router.get("/", response_model=List[TestSpecResponse])
async def list_tests(
    project_id: Optional[str] = Query(None, description="Filter by project ID"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags"),
    limit: int = Query(50, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    List test specifications.
    
    Returns a paginated list of test specifications filtered by the provided criteria.
    Results are automatically scoped to the user's tenant.
    """
    logger.debug("Listing test specifications",
                user_id=user.user_id,
                project_id=project_id,
                tags=tags,
                limit=limit,
                offset=offset)
    
    try:
        # Base query with tenant scoping
        query = db.query(TestSpecModel).join(ProjectModel).filter(
            ProjectModel.tenant_id == user.tenant_id
        )
        
        # Apply filters
        if project_id:
            if not is_valid_id(project_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid project ID format"
                )
            query = query.filter(TestSpecModel.project_id == project_id)
        
        if tags:
            # Filter tests that have any of the specified tags
            for tag in tags:
                query = query.filter(TestSpecModel.tags.any(tag))
        
        # Order by creation date (newest first) and apply pagination
        query = query.order_by(TestSpecModel.created_at.desc())
        tests = query.offset(offset).limit(limit).all()
        
        # Convert to response format
        results = []
        for test_spec in tests:
            from app.schemas.compiled_plan import CompiledPlan
            plan = CompiledPlan(**test_spec.plan_json)
            
            results.append(TestSpecResponse(
                id=str(test_spec.id),
                project_id=str(test_spec.project_id),
                name=test_spec.name,
                mode=test_spec.mode,
                plan=plan,
                tags=test_spec.tags,
                created_at=test_spec.created_at
            ))
        
        logger.info("Test specifications listed",
                   user_id=user.user_id,
                   count=len(results),
                   project_id=project_id)
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to list test specifications",
                    user_id=user.user_id,
                    error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list test specifications"
        )


@router.put("/{test_id}", response_model=TestSpecResponse)
async def update_test(
    test_id: str,
    request: CreateTestRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Update a test specification.
    
    Updates the test specification with new plan data and metadata.
    """
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    logger.info("Updating test specification",
               test_id=test_id,
               user_id=user.user_id)
    
    try:
        # Get existing test with project for tenant validation
        test_spec = db.query(TestSpecModel).options(
            joinedload(TestSpecModel.project)
        ).filter(TestSpecModel.id == test_id).first()
        
        if not test_spec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found"
            )
        
        # Validate tenant access
        validate_tenant_scope(test_spec.project.tenant_id, user)
        
        # Validate project if changing
        if str(test_spec.project_id) != request.project_id:
            new_project = db.query(ProjectModel).filter(
                ProjectModel.id == request.project_id
            ).first()
            
            if not new_project:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="New project not found"
                )
            
            validate_tenant_scope(new_project.tenant_id, user)
        
        # Update test specification
        test_spec.project_id = request.project_id
        test_spec.name = request.name
        test_spec.mode = request.mode
        test_spec.plan_json = request.plan.dict()
        test_spec.tags = request.tags
        
        db.commit()
        db.refresh(test_spec)
        
        # Convert to response format
        from app.schemas.compiled_plan import CompiledPlan
        plan = CompiledPlan(**test_spec.plan_json)
        
        response = TestSpecResponse(
            id=str(test_spec.id),
            project_id=str(test_spec.project_id),
            name=test_spec.name,
            mode=test_spec.mode,
            plan=plan,
            tags=test_spec.tags,
            created_at=test_spec.created_at
        )
        
        logger.info("Test specification updated",
                   test_id=test_id,
                   user_id=user.user_id)
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update test specification",
                    test_id=test_id,
                    user_id=user.user_id,
                    error=str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update test specification"
        )


@router.delete("/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test(
    test_id: str,
    db: Session = Depends(get_db),
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Delete a test specification.
    
    Permanently deletes the test specification and all associated runs and artifacts.
    """
    if not is_valid_id(test_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid test ID format"
        )
    
    logger.info("Deleting test specification",
               test_id=test_id,
               user_id=user.user_id)
    
    try:
        # Get test with project for tenant validation
        test_spec = db.query(TestSpecModel).options(
            joinedload(TestSpecModel.project)
        ).filter(TestSpecModel.id == test_id).first()
        
        if not test_spec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test not found"
            )
        
        # Validate tenant access
        validate_tenant_scope(test_spec.project.tenant_id, user)
        
        # TODO: Check if there are any active runs for this test
        # For now, we'll allow deletion regardless
        
        db.delete(test_spec)
        db.commit()
        
        logger.info("Test specification deleted",
                   test_id=test_id,
                   user_id=user.user_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete test specification",
                    test_id=test_id,
                    user_id=user.user_id,
                    error=str(e))
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete test specification"
        )