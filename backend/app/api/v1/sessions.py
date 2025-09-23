from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db import models
from app.services.exec_env import provision_exec_env, terminate_exec_env, get_exec_env_logs
from app.services.mcp_client import run_over_mcp, ping_mcp_server
import asyncio, datetime as dt
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["sessions"])

@router.post("/tests/{test_id}/run")
async def run_test(test_id: str):
    """Execute a test by running its steps through MCP"""
    
    # Create session
    with SessionLocal() as db:
        test = db.get(models.Test, test_id)
        if not test:
            raise HTTPException(404, "Test not found")

        sess = models.Session(test_id=test_id, status=models.SessionStatus.PROVISIONING)
        db.add(sess)
        db.commit()
        db.refresh(sess)
        session_id = sess.id

    try:
        # Provision execution environment
        logger.info(f"Provisioning exec environment for session {session_id}")
        env = provision_exec_env()
        
        with SessionLocal() as db:
            ee = models.ExecEnv(
                address=env.address,
                vnc_port=env.vnc_port,
                mcp_bridge_port=env.mcp_bridge_port,
                state=models.ExecEnvState.READY
            )
            db.add(ee)
            db.commit()
            db.refresh(ee)
            
            # Update session with exec env
            db.query(models.Session).filter(models.Session.id == session_id).update({
                models.Session.exec_env_id: ee.id,
                models.Session.status: models.SessionStatus.RUNNING,
                models.Session.started_at: dt.datetime.now(dt.timezone.utc)
            })
            db.commit()

        # Fetch test steps
        with SessionLocal() as db:
            steps = db.scalars(
                select(models.Step)
                .where(models.Step.test_id == test_id)
                .order_by(models.Step.ordinal)
            ).all()
            
            steps_payload = []
            for step in steps:
                if step.spec_json:
                    steps_payload.append(step.spec_json)
                else:
                    # Fallback to basic spec
                    steps_payload.append({
                        "ordinal": step.ordinal,
                        "op": step.kind,
                        "id": step.id
                    })

        # Use MCP bridge URL for both web and mobile tests
        bridge_url = f"http://{env.address}:{env.mcp_bridge_port}"

        # Wait for MCP bridge to be ready
        logger.info(f"Waiting for MCP bridge at {bridge_url}")
        max_retries = 30
        for _ in range(max_retries):
            if await ping_mcp_server(bridge_url):
                break
            await asyncio.sleep(1)
        else:
            raise Exception("MCP bridge failed to start")

        # Execute test through MCP
        logger.info(f"Executing test via MCP: {bridge_url}")
        result = await run_over_mcp(bridge_url, {
            "session_id": session_id,
            "steps": steps_payload
        })

        # Persist step results
        with SessionLocal() as db:
            for event in result.step_events:
                step_result = models.StepResult(
                    session_id=session_id,
                    step_id=event.get("step_id"),  # MCP should provide this
                    ordinal=event.get("step_ordinal", 0),
                    status=event.get("status", "UNKNOWN"),
                    metadata=event
                )
                # TODO: Extract and store artifact URLs from event evidence
                db.add(step_result)

            # Update session status
            final_status = models.SessionStatus.PASSED if result.status == "PASSED" else models.SessionStatus.FAILED
            db.query(models.Session).filter(models.Session.id == session_id).update({
                models.Session.status: final_status,
                models.Session.finished_at: dt.datetime.now(dt.timezone.utc),
                models.Session.stats: {
                    "total_steps": len(steps_payload),
                    "step_events": len(result.step_events),
                    "error": result.error
                }
            })
            db.commit()

        return {
            "session_id": session_id,
            "status": result.status,
            "step_count": len(result.step_events),
            "vnc_url": f"http://localhost:{env.vnc_port}",
            "error": result.error
        }

    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        
        # Update session status to failed
        with SessionLocal() as db:
            db.query(models.Session).filter(models.Session.id == session_id).update({
                models.Session.status: models.SessionStatus.FAILED,
                models.Session.finished_at: dt.datetime.now(dt.timezone.utc)
            })
            db.commit()
        
        # Clean up exec environment if it was created
        try:
            if 'env' in locals():
                terminate_exec_env(env.container_id)
        except:
            pass
            
        raise HTTPException(500, f"Test execution failed: {str(e)}")
    
    finally:
        # Clean up exec environment
        try:
            if 'env' in locals():
                terminate_exec_env(env.container_id)
        except Exception as cleanup_error:
            logger.warning(f"Failed to cleanup exec environment: {cleanup_error}")

@router.get("/sessions/{session_id}")
def get_session(session_id: str):
    """Get session details including results"""
    with SessionLocal() as db:
        session = db.get(models.Session, session_id)
        if not session:
            raise HTTPException(404, "Session not found")
            
        step_results = db.query(models.StepResult).filter(
            models.StepResult.session_id == session_id
        ).order_by(models.StepResult.ordinal).all()
        
        return {
            "id": session.id,
            "test_id": session.test_id,
            "status": session.status,
            "started_at": session.started_at,
            "finished_at": session.finished_at,
            "stats": session.stats,
            "artifacts": session.artifacts,
            "step_results": [
                {
                    "id": sr.id,
                    "step_id": sr.step_id,
                    "ordinal": sr.ordinal,
                    "status": sr.status,
                    "logs_address": sr.logs_address,
                    "screenshot_address": sr.screenshot_address,
                    "video_address": sr.video_address,
                    "metadata": sr.metadata
                }
                for sr in step_results
            ]
        }

@router.get("/tests/{test_id}/sessions")
def list_sessions(test_id: str):
    """List all sessions for a test"""
    with SessionLocal() as db:
        sessions = db.query(models.Session).filter(
            models.Session.test_id == test_id
        ).order_by(models.Session.created_at.desc()).all()
        
        return [
            {
                "id": session.id,
                "status": session.status,
                "started_at": session.started_at,
                "finished_at": session.finished_at,
                "stats": session.stats
            }
            for session in sessions
        ]