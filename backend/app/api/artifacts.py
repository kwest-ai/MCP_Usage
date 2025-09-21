"""
Artifacts API endpoints.
Handles test execution artifact management with secure presigned URLs.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from uuid import UUID

from app.api.deps import DatabaseSession, CurrentUser, CurrentTenantId
from app.core.models import RunModel, RunArtifactModel, TestSpecModel, ProjectModel
from app.security.auth import AuthenticatedUser, validate_tenant_scope
from app.runner.artifacts import get_artifact_storage
from app.telemetry.logging import get_logger
from app.utils.ids import is_valid_id

logger = get_logger(__name__)

router = APIRouter(prefix="/artifacts", tags=["artifacts"])


@router.get("/runs/{run_id}")
async def list_run_artifacts(
    run_id: str,
    artifact_type: Optional[str] = Query(None, description="Filter by artifact type"),
    db: Session = DatabaseSession,
    user: AuthenticatedUser = CurrentUser,
    tenant_id: str = CurrentTenantId
) -> Dict[str, Any]:
    """
    List all artifacts for a test run.
    
    Returns metadata for all artifacts associated with a test run,
    including presigned URLs for secure access.
    
    Args:
        run_id: Test run identifier
        artifact_type: Optional filter by artifact type (screenshot, trace, video, etc.)
        db: Database session
        user: Authenticated user
        tenant_id: Current tenant ID
        
    Returns:
        List of artifact metadata with download URLs
        
    Raises:
        HTTPException: If run not found or access denied
    """
    try:
        # Validate run ID format
        if not is_valid_id(run_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid run ID format"
            )
        
        # Get run and verify tenant access
        run = (db.query(RunModel)
               .join(RunModel.test_spec)
               .join(TestSpecModel.project)
               .filter(
                   RunModel.id == run_id,
                   ProjectModel.tenant_id == tenant_id
               )
               .first())
        
        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Run not found"
            )
        
        # Query artifacts with optional type filter
        query = db.query(RunArtifactModel).filter(RunArtifactModel.run_id == run_id)
        
        if artifact_type:
            query = query.filter(RunArtifactModel.artifact_type == artifact_type)
        
        artifacts = query.all()
        
        # Get artifact storage for presigned URLs
        artifact_storage = get_artifact_storage()
        
        # Build response with presigned URLs
        artifact_list = []
        for artifact in artifacts:
            try:
                # Generate presigned URL for download
                download_url = await artifact_storage.get_presigned_download_url(
                    artifact.s3_key,
                    expires_in=3600  # 1 hour
                )
                
                artifact_data = {
                    "id": str(artifact.id),
                    "type": artifact.artifact_type,
                    "name": artifact.filename,
                    "description": artifact.description,
                    "size_bytes": artifact.size_bytes,
                    "mime_type": artifact.mime_type,
                    "s3_key": artifact.s3_key,
                    "created_at": artifact.created_at.isoformat(),
                    "download_url": download_url,
                    "metadata": artifact.metadata_json or {}
                }
                
                artifact_list.append(artifact_data)
                
            except Exception as e:
                logger.warning(f"Failed to generate presigned URL for artifact {artifact.id}: {e}")
                # Include artifact without download URL
                artifact_data = {
                    "id": str(artifact.id),
                    "type": artifact.artifact_type,
                    "name": artifact.filename,
                    "description": artifact.description,
                    "size_bytes": artifact.size_bytes,
                    "mime_type": artifact.mime_type,
                    "s3_key": artifact.s3_key,
                    "created_at": artifact.created_at.isoformat(),
                    "download_url": None,
                    "metadata": artifact.metadata_json or {},
                    "error": "Failed to generate download URL"
                }
                artifact_list.append(artifact_data)
        
        logger.info(f"Listed {len(artifact_list)} artifacts for run {run_id}", extra={
            "run_id": run_id,
            "user_id": user.user_id,
            "tenant_id": tenant_id,
            "artifact_count": len(artifact_list),
            "artifact_type_filter": artifact_type
        })
        
        return {
            "success": True,
            "run_id": run_id,
            "total_artifacts": len(artifact_list),
            "artifact_type_filter": artifact_type,
            "artifacts": artifact_list
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list artifacts for run {run_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list artifacts: {str(e)}"
        )


@router.get("/runs/{run_id}/{artifact_id}")
async def get_artifact_details(
    run_id: str,
    artifact_id: str,
    db: Session = DatabaseSession,
    user: AuthenticatedUser = CurrentUser,
    tenant_id: str = CurrentTenantId
) -> Dict[str, Any]:
    """
    Get detailed information about a specific artifact.
    
    Returns complete metadata and presigned download URL for a single artifact.
    
    Args:
        run_id: Test run identifier
        artifact_id: Artifact identifier
        db: Database session
        user: Authenticated user
        tenant_id: Current tenant ID
        
    Returns:
        Detailed artifact information with download URL
        
    Raises:
        HTTPException: If artifact not found or access denied
    """
    try:
        # Validate IDs
        if not is_valid_id(run_id) or not is_valid_id(artifact_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid ID format"
            )
        
        # Get artifact with run and tenant validation
        artifact = (db.query(RunArtifactModel)
                   .join(RunModel)
                   .join(RunModel.test_spec)
                   .join(TestSpecModel.project)
                   .filter(
                       RunArtifactModel.id == artifact_id,
                       RunArtifactModel.run_id == run_id,
                       ProjectModel.tenant_id == tenant_id
                   )
                   .first())
        
        if not artifact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Artifact not found"
            )
        
        # Get artifact storage for presigned URL
        artifact_storage = get_artifact_storage()
        
        try:
            # Generate presigned URL for download
            download_url = await artifact_storage.get_presigned_download_url(
                artifact.s3_key,
                expires_in=3600  # 1 hour
            )
            
            # Also generate presigned URL for preview if it's an image
            preview_url = None
            if artifact.mime_type and artifact.mime_type.startswith('image/'):
                preview_url = await artifact_storage.get_presigned_download_url(
                    artifact.s3_key,
                    expires_in=3600,
                    response_content_disposition='inline'
                )
            
        except Exception as e:
            logger.warning(f"Failed to generate presigned URLs for artifact {artifact_id}: {e}")
            download_url = None
            preview_url = None
        
        artifact_data = {
            "id": str(artifact.id),
            "run_id": run_id,
            "type": artifact.artifact_type,
            "name": artifact.filename,
            "description": artifact.description,
            "size_bytes": artifact.size_bytes,
            "mime_type": artifact.mime_type,
            "s3_key": artifact.s3_key,
            "created_at": artifact.created_at.isoformat(),
            "download_url": download_url,
            "preview_url": preview_url,
            "metadata": artifact.metadata_json or {}
        }
        
        logger.info(f"Retrieved artifact details for {artifact_id}", extra={
            "artifact_id": artifact_id,
            "run_id": run_id,
            "user_id": user.user_id,
            "tenant_id": tenant_id,
            "artifact_type": artifact.artifact_type
        })
        
        return {
            "success": True,
            "artifact": artifact_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get artifact {artifact_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get artifact: {str(e)}"
        )


@router.get("/runs/{run_id}/{artifact_id}/download")
async def download_artifact(
    run_id: str,
    artifact_id: str,
    inline: bool = Query(False, description="Display inline instead of download"),
    db: Session = DatabaseSession,
    user: AuthenticatedUser = CurrentUser,
    tenant_id: str = CurrentTenantId
):
    """
    Download an artifact file.
    
    Redirects to a presigned S3 URL for secure artifact download.
    
    Args:
        run_id: Test run identifier
        artifact_id: Artifact identifier
        inline: Whether to display inline (for images/videos) or force download
        db: Database session
        user: Authenticated user
        tenant_id: Current tenant ID
        
    Returns:
        Redirect to presigned download URL
        
    Raises:
        HTTPException: If artifact not found or access denied
    """
    try:
        # Validate IDs
        if not is_valid_id(run_id) or not is_valid_id(artifact_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid ID format"
            )
        
        # Get artifact with run and tenant validation
        artifact = (db.query(RunArtifactModel)
                   .join(RunModel)
                   .join(RunModel.test_spec)
                   .join(TestSpecModel.project)
                   .filter(
                       RunArtifactModel.id == artifact_id,
                       RunArtifactModel.run_id == run_id,
                       ProjectModel.tenant_id == tenant_id
                   )
                   .first())
        
        if not artifact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Artifact not found"
            )
        
        # Get artifact storage
        artifact_storage = get_artifact_storage()
        
        # Generate presigned URL
        content_disposition = 'inline' if inline else f'attachment; filename="{artifact.filename}"'
        
        download_url = await artifact_storage.get_presigned_download_url(
            artifact.s3_key,
            expires_in=300,  # 5 minutes for direct download
            response_content_disposition=content_disposition
        )
        
        logger.info(f"Artifact download initiated for {artifact_id}", extra={
            "artifact_id": artifact_id,
            "run_id": run_id,
            "user_id": user.user_id,
            "tenant_id": tenant_id,
            "inline": inline,
            "filename": artifact.filename
        })
        
        # Redirect to presigned URL
        return RedirectResponse(
            url=download_url,
            status_code=status.HTTP_302_FOUND
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download artifact {artifact_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download artifact: {str(e)}"
        )


@router.delete("/runs/{run_id}/{artifact_id}")
async def delete_artifact(
    run_id: str,
    artifact_id: str,
    db: Session = DatabaseSession,
    user: AuthenticatedUser = CurrentUser,
    tenant_id: str = CurrentTenantId
) -> Dict[str, Any]:
    """
    Delete a specific artifact.
    
    Removes the artifact from both the database and S3 storage.
    
    Args:
        run_id: Test run identifier
        artifact_id: Artifact identifier
        db: Database session
        user: Authenticated user
        tenant_id: Current tenant ID
        
    Returns:
        Success confirmation
        
    Raises:
        HTTPException: If artifact not found or access denied
    """
    try:
        # Validate IDs
        if not is_valid_id(run_id) or not is_valid_id(artifact_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid ID format"
            )
        
        # Get artifact with run and tenant validation
        artifact = (db.query(RunArtifactModel)
                   .join(RunModel)
                   .join(RunModel.test_spec)
                   .join(TestSpecModel.project)
                   .filter(
                       RunArtifactModel.id == artifact_id,
                       RunArtifactModel.run_id == run_id,
                       ProjectModel.tenant_id == tenant_id
                   )
                   .first())
        
        if not artifact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Artifact not found"
            )
        
        # Store artifact info for logging
        s3_key = artifact.s3_key
        filename = artifact.filename
        artifact_type = artifact.artifact_type
        
        # Delete from S3 first
        artifact_storage = get_artifact_storage()
        
        try:
            await artifact_storage.delete_artifact(s3_key)
            logger.info(f"Deleted artifact from S3: {s3_key}")
        except Exception as e:
            logger.warning(f"Failed to delete artifact from S3: {e}")
            # Continue with database deletion even if S3 deletion fails
        
        # Delete from database
        db.delete(artifact)
        db.commit()
        
        logger.info(f"Artifact deleted successfully", extra={
            "artifact_id": artifact_id,
            "run_id": run_id,
            "user_id": user.user_id,
            "tenant_id": tenant_id,
            "s3_key": s3_key,
            "filename": filename,
            "artifact_type": artifact_type
        })
        
        return {
            "success": True,
            "message": "Artifact deleted successfully",
            "artifact_id": artifact_id,
            "filename": filename
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete artifact {artifact_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete artifact: {str(e)}"
        )


@router.get("/types")
async def list_artifact_types(
    user: AuthenticatedUser = CurrentUser
) -> Dict[str, Any]:
    """
    List all available artifact types.
    
    Returns metadata about supported artifact types and their descriptions.
    
    Args:
        user: Authenticated user
        
    Returns:
        List of supported artifact types
    """
    try:
        artifact_types = [
            {
                "type": "screenshot",
                "description": "Browser screenshots captured during test execution",
                "mime_types": ["image/png", "image/jpeg"],
                "typical_size": "50KB - 500KB"
            },
            {
                "type": "trace",
                "description": "Playwright execution traces with timeline and network data",
                "mime_types": ["application/zip"],
                "typical_size": "100KB - 5MB"
            },
            {
                "type": "video",
                "description": "Screen recordings of browser automation",
                "mime_types": ["video/webm", "video/mp4"],
                "typical_size": "1MB - 50MB"
            },
            {
                "type": "har",
                "description": "HTTP Archive files with network request/response data",
                "mime_types": ["application/json"],
                "typical_size": "10KB - 1MB"
            },
            {
                "type": "log",
                "description": "Console logs and browser debug information",
                "mime_types": ["text/plain", "application/json"],
                "typical_size": "1KB - 100KB"
            },
            {
                "type": "report",
                "description": "Test execution reports and summaries",
                "mime_types": ["application/json", "text/html"],
                "typical_size": "5KB - 200KB"
            }
        ]
        
        return {
            "success": True,
            "total_types": len(artifact_types),
            "artifact_types": artifact_types
        }
        
    except Exception as e:
        logger.error(f"Failed to list artifact types: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list artifact types: {str(e)}"
        )