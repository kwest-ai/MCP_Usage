"""
Project API endpoints.
Handles project management: creation, listing, and retrieval.
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from uuid import UUID
from pydantic import BaseModel

from app.core.db import get_db
from app.security.auth import get_tenant_id
from app.core.models import ProjectModel, TestSpecModel, RunModel
from app.telemetry.logging import get_logger
from app.utils.ids import generate_ulid

logger = get_logger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


class CreateProjectRequest(BaseModel):
    """Request model for creating a new project."""
    name: str
    description: Optional[str] = None


class ProjectResponse(BaseModel):
    """Response model for project data."""
    id: str
    name: str
    description: Optional[str]
    tenant_id: str
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    """Response model for project list."""
    projects: List[ProjectResponse]


class ProjectStatsResponse(BaseModel):
    """Response model for project statistics."""
    total_tests: int
    total_runs: int
    success_rate: float
    recent_activity: int  # runs in last 7 days


class ProjectDetailResponse(ProjectResponse):
    """Detailed project response with statistics."""
    stats: ProjectStatsResponse


@router.get("/", response_model=ProjectListResponse)
async def list_projects(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db)
):
    """Get all projects for the current tenant."""
    try:
        projects = db.query(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).all()
        
        project_responses = []
        for project in projects:
            project_responses.append(ProjectResponse(
                id=str(project.id),
                name=project.name,
                description=getattr(project, 'description', None),
                tenant_id=str(project.tenant_id),
                created_at=getattr(project, 'created_at', '').isoformat() if hasattr(project, 'created_at') and project.created_at else '',
                updated_at=getattr(project, 'updated_at', '').isoformat() if hasattr(project, 'updated_at') and project.updated_at else ''
            ))
        
        return ProjectListResponse(projects=project_responses)
        
    except Exception as e:
        logger.error(f"Error listing projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve projects"
        )


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    request: CreateProjectRequest,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db)
):
    """Create a new project."""
    try:
        # Create new project
        project = ProjectModel(
            tenant_id=tenant_id,
            name=request.name
        )
        
        # Add description if provided
        if hasattr(ProjectModel, 'description') and request.description:
            project.description = request.description
        
        db.add(project)
        db.commit()
        db.refresh(project)
        
        return ProjectResponse(
            id=str(project.id),
            name=project.name,
            description=getattr(project, 'description', None),
            tenant_id=str(project.tenant_id),
            created_at=getattr(project, 'created_at', '').isoformat() if hasattr(project, 'created_at') and project.created_at else '',
            updated_at=getattr(project, 'updated_at', '').isoformat() if hasattr(project, 'updated_at') and project.updated_at else ''
        )
        
    except Exception as e:
        logger.error(f"Error creating project: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project"
        )


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: str,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db)
):
    """Get a specific project with detailed statistics."""
    try:
        # Get project
        project = db.query(ProjectModel).filter(
            ProjectModel.id == project_id,
            ProjectModel.tenant_id == tenant_id
        ).first()
        
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        
        # Calculate statistics
        total_tests = db.query(TestSpecModel).filter(
            TestSpecModel.project_id == project_id
        ).count()
        
        total_runs = db.query(RunModel).join(TestSpecModel).filter(
            TestSpecModel.project_id == project_id
        ).count()
        
        # Calculate success rate
        completed_runs = db.query(RunModel).join(TestSpecModel).filter(
            TestSpecModel.project_id == project_id,
            RunModel.status.in_(['passed', 'failed'])
        ).count()
        
        passed_runs = db.query(RunModel).join(TestSpecModel).filter(
            TestSpecModel.project_id == project_id,
            RunModel.status == 'passed'
        ).count()
        
        success_rate = (passed_runs / completed_runs * 100) if completed_runs > 0 else 0.0
        
        # Recent activity (last 7 days)
        from datetime import datetime, timedelta
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_activity = db.query(RunModel).join(TestSpecModel).filter(
            TestSpecModel.project_id == project_id,
            RunModel.started_at >= week_ago
        ).count()
        
        stats = ProjectStatsResponse(
            total_tests=total_tests,
            total_runs=total_runs,
            success_rate=success_rate,
            recent_activity=recent_activity
        )
        
        return ProjectDetailResponse(
            id=str(project.id),
            name=project.name,
            description=getattr(project, 'description', None),
            tenant_id=str(project.tenant_id),
            created_at=getattr(project, 'created_at', '').isoformat() if hasattr(project, 'created_at') and project.created_at else '',
            updated_at=getattr(project, 'updated_at', '').isoformat() if hasattr(project, 'updated_at') and project.updated_at else '',
            stats=stats
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve project"
        )