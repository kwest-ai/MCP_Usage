from fastapi import APIRouter, Body
from app.services.minio_client import presign_put, presign_get, new_object_key

router = APIRouter(tags=["artifacts"])

@router.post("/artifacts/upload-url")
def upload_url(session_id: str = Body(...), filename: str = Body(...)):
    """Generate presigned URL for uploading artifacts"""
    key = new_object_key(session_id, filename)
    return {"key": key, "put_url": presign_put(key)}

@router.post("/artifacts/download-url")
def download_url(object_key: str = Body(...)):
    """Generate presigned URL for downloading artifacts"""
    return {"get_url": presign_get(object_key)}