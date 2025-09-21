"""
Dashboard API endpoints.
Provides overview statistics and metrics for the dashboard.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta

from app.core.db import get_db
from app.security.auth import get_tenant_id
from app.core.models import RunModel, TestSpecModel, ProjectModel
from pydantic import BaseModel
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


class DashboardStats(BaseModel):
    """Dashboard statistics response model."""
    total_projects: int
    total_tests: int
    total_runs: int
    total_runs_last_7_days: int
    total_runs_last_24_hours: int
    success_rate: float
    recent_runs: list[Dict[str, Any]]
    runs_by_status: Dict[str, int]


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    days: int = Query(default=7, ge=1, le=90, description="Number of days to look back for recent activity")
):
    """Get dashboard statistics for the current tenant."""
    try:
        # Get total counts
        total_projects = db.query(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).count()
        
        total_tests = db.query(TestSpecModel).join(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).count()
        
        total_runs = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).count()
        
        # Get runs in the last 7 days
        week_ago = datetime.utcnow() - timedelta(days=7)
        total_runs_last_7_days = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            and_(
                ProjectModel.tenant_id == tenant_id,
                RunModel.started_at >= week_ago
            )
        ).count()
        
        # Get runs in the last 24 hours
        day_ago = datetime.utcnow() - timedelta(hours=24)
        total_runs_last_24_hours = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            and_(
                ProjectModel.tenant_id == tenant_id,
                RunModel.started_at >= day_ago
            )
        ).count()
        
        # Calculate success rate (passed runs / total completed runs)
        completed_runs = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            and_(
                ProjectModel.tenant_id == tenant_id,
                RunModel.status.in_(['passed', 'failed'])
            )
        ).count()
        
        passed_runs = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            and_(
                ProjectModel.tenant_id == tenant_id,
                RunModel.status == 'passed'
            )
        ).count()
        
        success_rate = (passed_runs / completed_runs * 100) if completed_runs > 0 else 0.0
        
        # Get runs by status
        runs_by_status_query = db.query(
            RunModel.status,
            func.count(RunModel.id).label('count')
        ).join(TestSpecModel).join(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).group_by(RunModel.status).all()
        
        runs_by_status = {status: count for status, count in runs_by_status_query}
        
        # Ensure all statuses are represented
        for status in ['queued', 'running', 'passed', 'failed', 'canceled']:
            if status not in runs_by_status:
                runs_by_status[status] = 0
        
        # Get recent runs (last 10)
        recent_runs_query = db.query(RunModel).join(TestSpecModel).join(ProjectModel).filter(
            ProjectModel.tenant_id == tenant_id
        ).order_by(RunModel.started_at.desc()).limit(10).all()
        
        recent_runs = []
        for run in recent_runs_query:
            recent_runs.append({
                "id": str(run.id),
                "test_name": run.test_spec.name,
                "status": run.status,
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "ended_at": run.ended_at.isoformat() if run.ended_at else None,
                "created_by": run.created_by,
                "project_name": run.test_spec.project.name
            })
        
        return DashboardStats(
            total_projects=total_projects,
            total_tests=total_tests,
            total_runs=total_runs,
            total_runs_last_7_days=total_runs_last_7_days,
            total_runs_last_24_hours=total_runs_last_24_hours,
            success_rate=success_rate,
            recent_runs=recent_runs,
            runs_by_status=runs_by_status
        )
        
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {e}")
        # Return empty stats on error to avoid breaking the dashboard
        return DashboardStats(
            total_projects=0,
            total_tests=0,
            total_runs=0,
            total_runs_last_7_days=0,
            total_runs_last_24_hours=0,
            success_rate=0.0,
            recent_runs=[],
            runs_by_status={
                'queued': 0,
                'running': 0,
                'passed': 0,
                'failed': 0,
                'canceled': 0
            }
        )