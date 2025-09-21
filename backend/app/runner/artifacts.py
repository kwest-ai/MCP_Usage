"""
Artifact management for test execution.
Handles saving screenshots, traces, HAR files, and ARIA snapshots to S3-compatible storage.
"""

import hashlib
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, BinaryIO
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.utils.config import get_settings
from app.utils.ids import generate_ulid
from app.telemetry.logging import get_logger

logger = get_logger(__name__)


class ArtifactStorage:
    """S3-compatible storage client for test artifacts."""
    
    def __init__(self):
        self.settings = get_settings()
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of S3 client."""
        if self._client is None:
            self._client = boto3.client(
                's3',
                endpoint_url=self.settings.s3_endpoint,
                aws_access_key_id=self.settings.s3_access_key,
                aws_secret_access_key=self.settings.s3_secret_key,
                region_name=self.settings.s3_region,
                config=Config(
                    signature_version='s3v4',
                    s3={
                        'addressing_style': 'path'
                    }
                ),
                use_ssl=self.settings.s3_secure
            )
        return self._client
    
    def ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            self.client.head_bucket(Bucket=self.settings.s3_bucket)
            logger.debug("Bucket exists", bucket=self.settings.s3_bucket)
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.info("Creating bucket", bucket=self.settings.s3_bucket)
                try:
                    if self.settings.s3_region == 'us-east-1':
                        self.client.create_bucket(Bucket=self.settings.s3_bucket)
                    else:
                        self.client.create_bucket(
                            Bucket=self.settings.s3_bucket,
                            CreateBucketConfiguration={'LocationConstraint': self.settings.s3_region}
                        )
                    logger.info("Bucket created", bucket=self.settings.s3_bucket)
                except ClientError as create_error:
                    logger.error("Failed to create bucket", 
                               bucket=self.settings.s3_bucket, 
                               error=str(create_error))
                    raise
            else:
                logger.error("Failed to check bucket", 
                           bucket=self.settings.s3_bucket,
                           error=str(e))
                raise
    
    def save_artifact(
        self,
        run_id: str,
        artifact_kind: str,
        file_path: Path,
        step_index: Optional[int] = None,
        custom_key: Optional[str] = None
    ) -> tuple[str, str, int]:
        """
        Save artifact to storage and return S3 URI, SHA256 hash, and file size.
        
        Args:
            run_id: Test run ID
            artifact_kind: Type of artifact (screenshot, trace, har, etc.)
            file_path: Local path to the file
            step_index: Optional step index for step-specific artifacts
            custom_key: Optional custom S3 key
            
        Returns:
            Tuple of (s3_uri, sha256_hash, file_size_bytes)
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Artifact file not found: {file_path}")
        
        # Generate S3 key
        if custom_key:
            s3_key = custom_key
        else:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            step_suffix = f"_step_{step_index}" if step_index is not None else ""
            artifact_id = generate_ulid()
            file_extension = file_path.suffix
            s3_key = f"runs/{run_id}/{artifact_kind}/{timestamp}{step_suffix}_{artifact_id}{file_extension}"
        
        # Calculate file hash and size
        sha256_hash = self._calculate_sha256(file_path)
        file_size = file_path.stat().st_size
        
        try:
            self.ensure_bucket_exists()
            
            # Upload file
            logger.info("Uploading artifact", 
                       run_id=run_id, 
                       kind=artifact_kind, 
                       s3_key=s3_key,
                       size_bytes=file_size)
            
            with open(file_path, 'rb') as f:
                self.client.upload_fileobj(
                    f,
                    self.settings.s3_bucket,
                    s3_key,
                    ExtraArgs={
                        'Metadata': {
                            'run-id': run_id,
                            'artifact-kind': artifact_kind,
                            'step-index': str(step_index) if step_index is not None else '',
                            'sha256': sha256_hash
                        }
                    }
                )
            
            s3_uri = f"s3://{self.settings.s3_bucket}/{s3_key}"
            
            logger.info("Artifact uploaded successfully",
                       run_id=run_id,
                       s3_uri=s3_uri,
                       sha256=sha256_hash[:16] + "...")
            
            return s3_uri, sha256_hash, file_size
            
        except ClientError as e:
            logger.error("Failed to upload artifact",
                        run_id=run_id,
                        s3_key=s3_key,
                        error=str(e))
            raise
    
    def save_artifact_from_bytes(
        self,
        run_id: str,
        artifact_kind: str,
        data: bytes,
        filename: str,
        step_index: Optional[int] = None
    ) -> tuple[str, str, int]:
        """
        Save artifact from bytes data to storage.
        
        Args:
            run_id: Test run ID
            artifact_kind: Type of artifact
            data: File data as bytes
            filename: Original filename with extension
            step_index: Optional step index
            
        Returns:
            Tuple of (s3_uri, sha256_hash, file_size_bytes)
        """
        # Generate S3 key
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        step_suffix = f"_step_{step_index}" if step_index is not None else ""
        artifact_id = generate_ulid()
        file_extension = Path(filename).suffix
        s3_key = f"runs/{run_id}/{artifact_kind}/{timestamp}{step_suffix}_{artifact_id}{file_extension}"
        
        # Calculate hash and size
        sha256_hash = hashlib.sha256(data).hexdigest()
        file_size = len(data)
        
        try:
            self.ensure_bucket_exists()
            
            logger.info("Uploading artifact from bytes", 
                       run_id=run_id, 
                       kind=artifact_kind, 
                       s3_key=s3_key,
                       size_bytes=file_size)
            
            self.client.put_object(
                Bucket=self.settings.s3_bucket,
                Key=s3_key,
                Body=data,
                Metadata={
                    'run-id': run_id,
                    'artifact-kind': artifact_kind,
                    'step-index': str(step_index) if step_index is not None else '',
                    'sha256': sha256_hash
                }
            )
            
            s3_uri = f"s3://{self.settings.s3_bucket}/{s3_key}"
            
            logger.info("Artifact uploaded successfully from bytes",
                       run_id=run_id,
                       s3_uri=s3_uri,
                       sha256=sha256_hash[:16] + "...")
            
            return s3_uri, sha256_hash, file_size
            
        except ClientError as e:
            logger.error("Failed to upload artifact from bytes",
                        run_id=run_id,
                        s3_key=s3_key,
                        error=str(e))
            raise
    
    def generate_presigned_url(
        self,
        s3_uri: str,
        expires_in: int = 600
    ) -> str:
        """
        Generate a presigned URL for artifact access.
        
        Args:
            s3_uri: S3 URI (s3://bucket/key)
            expires_in: URL expiration time in seconds (default 10 minutes)
            
        Returns:
            Presigned URL string
        """
        # Parse S3 URI
        if not s3_uri.startswith('s3://'):
            raise ValueError(f"Invalid S3 URI: {s3_uri}")
        
        uri_parts = s3_uri[5:].split('/', 1)  # Remove 's3://' prefix
        if len(uri_parts) != 2:
            raise ValueError(f"Invalid S3 URI format: {s3_uri}")
        
        bucket, key = uri_parts
        
        try:
            presigned_url = self.client.generate_presigned_url(
                'get_object',
                Params={'Bucket': bucket, 'Key': key},
                ExpiresIn=expires_in
            )
            
            logger.debug("Generated presigned URL",
                        s3_uri=s3_uri,
                        expires_in=expires_in)
            
            return presigned_url
            
        except ClientError as e:
            logger.error("Failed to generate presigned URL",
                        s3_uri=s3_uri,
                        error=str(e))
            raise
    
    async def get_presigned_download_url(
        self,
        s3_key: str,
        expires_in: int = 3600,
        response_content_disposition: Optional[str] = None
    ) -> str:
        """
        Generate a presigned URL for downloading an artifact.
        
        Args:
            s3_key: S3 object key
            expires_in: URL expiration time in seconds
            response_content_disposition: Content-Disposition header value
            
        Returns:
            Presigned download URL
        """
        try:
            params = {
                'Bucket': self.settings.s3_bucket,
                'Key': s3_key
            }
            
            if response_content_disposition:
                params['ResponseContentDisposition'] = response_content_disposition
                
            presigned_url = self.client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expires_in
            )
            
            logger.debug("Generated presigned download URL",
                        s3_key=s3_key,
                        expires_in=expires_in)
                        
            return presigned_url
            
        except ClientError as e:
            logger.error("Failed to generate presigned download URL",
                        s3_key=s3_key,
                        error=str(e))
            raise
    
    async def delete_artifact(self, s3_key: str) -> bool:
        """
        Delete an artifact from S3 storage.
        
        Args:
            s3_key: S3 object key to delete
            
        Returns:
            True if deletion successful, False otherwise
        """
        try:
            self.client.delete_object(
                Bucket=self.settings.s3_bucket,
                Key=s3_key
            )
            
            logger.info("Artifact deleted from S3",
                       s3_key=s3_key,
                       bucket=self.settings.s3_bucket)
            
            return True
            
        except ClientError as e:
            logger.error("Failed to delete artifact from S3",
                        s3_key=s3_key,
                        error=str(e))
            return False
    
    def _calculate_sha256(self, file_path: Path) -> str:
        """Calculate SHA256 hash of a file."""
        hash_sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()


# Global storage instance
_storage: Optional[ArtifactStorage] = None


def get_artifact_storage() -> ArtifactStorage:
    """Get the global artifact storage instance."""
    global _storage
    if _storage is None:
        _storage = ArtifactStorage()
    return _storage


# Helper functions for common operations

async def save_screenshot(
    run_id: str,
    step_index: int,
    screenshot_data: bytes
) -> tuple[str, str, int]:
    """Save a screenshot artifact."""
    storage = get_artifact_storage()
    return storage.save_artifact_from_bytes(
        run_id=run_id,
        artifact_kind="screenshot",
        data=screenshot_data,
        filename=f"step_{step_index}.png",
        step_index=step_index
    )


async def save_trace(run_id: str, trace_path: Path) -> tuple[str, str, int]:
    """Save a Playwright trace artifact."""
    storage = get_artifact_storage()
    return storage.save_artifact(
        run_id=run_id,
        artifact_kind="trace",
        file_path=trace_path
    )


async def save_har(run_id: str, har_path: Path) -> tuple[str, str, int]:
    """Save a HAR (HTTP Archive) artifact."""
    storage = get_artifact_storage()
    return storage.save_artifact(
        run_id=run_id,
        artifact_kind="har",
        file_path=har_path
    )


async def save_aria_snapshot(
    run_id: str,
    step_index: int,
    aria_data: dict
) -> tuple[str, str, int]:
    """Save an ARIA accessibility snapshot."""
    import json
    
    storage = get_artifact_storage()
    aria_json = json.dumps(aria_data, indent=2).encode('utf-8')
    
    return storage.save_artifact_from_bytes(
        run_id=run_id,
        artifact_kind="aria",
        data=aria_json,
        filename=f"aria_step_{step_index}.json",
        step_index=step_index
    )