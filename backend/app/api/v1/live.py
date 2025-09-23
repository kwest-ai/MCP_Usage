from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from typing import Dict, Any

from app.services.live_runner import (
    live_start, live_stop, live_execute_step, live_run_all, sse_events, live_reset
)

router = APIRouter(tags=["live-builder"])


@router.post("/live/{test_id}/start")
async def api_live_start(test_id: str):
    try:
        return await live_start(test_id)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/live/{test_id}/stop")
async def api_live_stop(test_id: str):
    try:
        return await live_stop(test_id)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/live/{test_id}/step")
async def api_live_step(test_id: str, payload: Dict[str, Any]):
    """Accepts {instruction} or {action, params}. Executes immediately and persists the step."""
    try:
        return await live_execute_step(test_id, payload)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/live/{test_id}/run-all")
async def api_live_run_all(test_id: str):
    try:
        return await live_run_all(test_id)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/live/{test_id}/events")
async def api_live_events(test_id: str):
    return StreamingResponse(sse_events(test_id), media_type="text/event-stream")


@router.post("/live/{test_id}/reset")
async def api_live_reset(test_id: str):
    try:
        return await live_reset(test_id)
    except Exception as e:
        raise HTTPException(400, str(e))
