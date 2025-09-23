import boto3, uuid
from app.core.config import settings

_s3 = boto3.client(
    "s3",
    endpoint_url=("https://" if settings.MINIO_SECURE else "http://") + settings.MINIO_ENDPOINT,
    aws_access_key_id=settings.MINIO_ACCESS_KEY,
    aws_secret_access_key=settings.MINIO_SECRET_KEY,
)

def presign_put(object_key: str, expires=3600):
    return _s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.MINIO_BUCKET, "Key": object_key},
        ExpiresIn=expires,
    )

def presign_get(object_key: str, expires=3600):
    return _s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.MINIO_BUCKET, "Key": object_key},
        ExpiresIn=expires,
    )

def new_object_key(session_id: str, filename: str) -> str:
    return f"{session_id}/{uuid.uuid4()}_{filename}"