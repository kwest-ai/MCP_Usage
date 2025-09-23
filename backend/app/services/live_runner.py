import asyncio
import json
from dataclasses import dataclass
from typing import Dict, Any, Optional, AsyncGenerator

from app.db.session import SessionLocal
from app.db import models
from app.services.mcp_client import SuperGatewayClient
from app.services.agent_orchestrator import plan_with_llm


@dataclass
class LiveSession:
    test_id: str
    session_id: str
    client: SuperGatewayClient
    events: "asyncio.Queue[dict]"
    next_ordinal: int


_live_sessions: dict[str, LiveSession] = {}


async def _get_or_create_live_session(test_id: str) -> LiveSession:
    if test_id in _live_sessions:
        return _live_sessions[test_id]

    # Create a DB session row and a persistent MCP client (shared container URL)
    with SessionLocal() as db:
        test = db.get(models.Test, test_id)
        if not test:
            raise ValueError("Test not found")

        sess = models.Session(test_id=test_id, status=models.SessionStatus.RUNNING, trigger="live")
        db.add(sess)
        db.commit()
        db.refresh(sess)

        # Determine next ordinal
        existing = db.query(models.Step).filter(models.Step.test_id == test_id).order_by(models.Step.ordinal.desc()).first()
        next_ord = (existing.ordinal + 1) if existing else 1

        # Use configured Playwright MCP Gateway (shared)
        client = SuperGatewayClient(service_url=test.config.get("mcp_url") or "http://playwright-mcp-gateway:3001")
        await client.initialize()

        ls = LiveSession(
            test_id=test_id,
            session_id=sess.id,
            client=client,
            events=asyncio.Queue(),
            next_ordinal=next_ord,
        )
        _live_sessions[test_id] = ls
        return ls


async def live_start(test_id: str) -> Dict[str, Any]:
    ls = await _get_or_create_live_session(test_id)
    return {"session_id": ls.session_id}


async def live_stop(test_id: str) -> Dict[str, Any]:
    ls = _live_sessions.pop(test_id, None)
    if not ls:
        return {"ok": True, "message": "No live session"}

    try:
        await ls.client.close()
    finally:
        with SessionLocal() as db:
            db.query(models.Session).filter(models.Session.id == ls.session_id).update({
                models.Session.status: models.SessionStatus.PASSED
            })
            db.commit()
    return {"ok": True}


async def _append_step_db(test_id: str, kind: str, spec_json: dict) -> models.Step:
    with SessionLocal() as db:
        # Determine next ordinal safely
        last = db.query(models.Step).filter(models.Step.test_id == test_id).order_by(models.Step.ordinal.desc()).first()
        next_ord = (last.ordinal + 1) if last else 1
        step = models.Step(test_id=test_id, ordinal=next_ord, kind=kind, spec_json=spec_json)
        db.add(step)
        db.commit()
        db.refresh(step)
        return step


async def live_execute_step(test_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Accepts {instruction: str} and uses the same backend logic as the agent endpoint."""
    
    # Check if this is an instruction (use intelligent agent)
    if "instruction" in payload and payload["instruction"]:
        print(f"🔥 LIVE API: Processing instruction with intelligent agent: {payload['instruction']}")
        
        # FIRST: Save the instruction as a step to the database
        instruction_step_spec = {
            "action": "instruction", 
            "params": {"instruction": payload["instruction"]}
        }
        step_model = await _append_step_db(test_id, kind="instruction", spec_json=instruction_step_spec)
        print(f"🔥 LIVE API: Saved instruction step to database with ID: {step_model.id}")
        
        # THEN: Execute using intelligent agent
        from app.services.agent_orchestrator import run_instruction
        result = await run_instruction(payload["instruction"])
        
        print(f"🔥 LIVE API: Intelligent agent completed successfully")
        
        # Add step metadata to the result
        result["step_id"] = step_model.id
        result["step_ordinal"] = step_model.ordinal
        result["type"] = "step.event"
        
        # Return the result with step metadata
        return result
    
    # For backward compatibility with direct {action, params} format
    ls = await _get_or_create_live_session(test_id)
    step_spec = {"action": payload.get("action"), "params": payload.get("params", {})}
    step_model = await _append_step_db(test_id, kind="action", spec_json=step_spec)

    # Auto-run toggle (default True)
    auto = payload.get("auto", True)
    if not auto:
        queued_evt = {
            "type": "step.event",
            "step_id": step_model.id,
            "step_ordinal": step_model.ordinal,
            "status": "QUEUED",
            "step": step_spec,
        }
        await ls.events.put(queued_evt)
        return queued_evt

    # Execute and record result for this specific step
    return await _execute_existing_step(ls, step_model, step_spec)


async def live_run_all(test_id: str) -> Dict[str, Any]:
    """Execute all existing steps in order without creating duplicate steps."""
    ls = await _get_or_create_live_session(test_id)
    # Fetch all steps ordered
    with SessionLocal() as db:
        steps = (
            db.query(models.Step)
            .filter(models.Step.test_id == test_id)
            .order_by(models.Step.ordinal)
            .all()
        )

    results: list[dict] = []
    for s in steps:
        spec = s.spec_json or {}
        evt = await _execute_existing_step(ls, s, spec)
        results.append(evt)
    return {"ok": True, "count": len(results)}


async def _execute_existing_step(ls: LiveSession, step_model: models.Step, step_spec: dict) -> Dict[str, Any]:
    """Execute an already-persisted step and write a StepResult; emit SSE events."""
    # Emit RUNNING event
    event = {
        "type": "step.event",
        "step_id": step_model.id,
        "step_ordinal": step_model.ordinal,
        "status": "RUNNING",
        "step": step_spec,
    }
    await ls.events.put(event)

    # Call tool
    try:
        # Special handling for instruction steps - process through agent orchestrator
        if step_spec.get("action") == "instruction":
            instruction = step_spec.get("params", {}).get("instruction", "")
            if instruction:
                print(f"🔥 Executing instruction step: {instruction}")
                from app.services.agent_orchestrator import run_instruction
                result = await run_instruction(instruction)
            else:
                result = {"error": "No instruction provided for instruction step"}
        else:
            # Direct MCP tool call for non-instruction steps
            result = await ls.client.call_tool(step_spec.get("action", ""), step_spec.get("params", {}))
            
        status = "PASSED"
        err: Optional[str] = None
    except Exception as e:
        result = {"error": str(e)}
        status = "FAILED"
        err = str(e)

    # Persist StepResult
    with SessionLocal() as db:
        sr = models.StepResult(
            session_id=ls.session_id,
            step_id=step_model.id,
            ordinal=step_model.ordinal,
            status=status,
            step_metadata={"result": result},
        )
        db.add(sr)
        db.commit()

    final_event = {**event, "status": status, "result": result, "error": err}
    await ls.events.put(final_event)
    return final_event


async def live_reset(test_id: str) -> Dict[str, Any]:
    """Delete all steps for a test (for UI Reset button). Does not delete the test itself.
    Also clears any queued events in memory for the live session.
    """
    # Clear DB steps and related results
    with SessionLocal() as db:
        # First delete step results that reference the steps
        step_ids_result = db.query(models.Step.id).filter(models.Step.test_id == test_id).all()
        step_ids = [row[0] for row in step_ids_result]
        
        if step_ids:
            # Delete step results first
            db.query(models.StepResult).filter(models.StepResult.step_id.in_(step_ids)).delete(synchronize_session=False)
        
        # Then delete the steps
        db.query(models.Step).filter(models.Step.test_id == test_id).delete(synchronize_session=False)
        db.commit()

    # Clear in-memory session queue if present
    ls = _live_sessions.get(test_id)
    if ls:
        try:
            while not ls.events.empty():
                ls.events.get_nowait()
        except Exception:
            pass
    return {"ok": True}


async def sse_events(test_id: str) -> AsyncGenerator[bytes, None]:
    ls = await _get_or_create_live_session(test_id)

    async def gen():
        while True:
            evt = await ls.events.get()
            data = json.dumps(evt)
            yield f"event: step\ndata: {data}\n\n".encode()

    async for chunk in gen():
        yield chunk
