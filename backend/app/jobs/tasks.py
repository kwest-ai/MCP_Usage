"""
Background task definitions for test execution.
These tasks are executed by RQ workers in the background.
"""

import os
import time
import asyncio
from datetime import datetime
from typing import Dict, Any, List
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from rq import get_current_job
from rq.decorators import job

from app.core.db import get_db
from app.core.models import RunModel, TestSpecModel, TestSessionModel, SessionTaskModel
from app.jobs.queue import publish_event, get_redis_connection
from app.telemetry.logging import get_logger
from app.utils.ids import generate_ulid

logger = get_logger(__name__)


def run_execute(run_id: str) -> Dict[str, Any]:
    """
    Execute a test run with the specified browser matrix.
    This is the main task that gets enqueued when a run is started.
    
    Args:
        run_id: ID of the test run to execute
        
    Returns:
        Dictionary with execution results
    """
    logger.info("Starting test run execution", run_id=run_id)
    
    # Publish run started event
    publish_event(f"runs:{run_id}", {
        "event": "run.started",
        "run_id": run_id,
        "timestamp": datetime.utcnow().isoformat()
    })
    
    try:
        # Get run and test spec from database
        with next(get_db()) as db:
            run = db.query(RunModel).filter(RunModel.id == run_id).first()
            if not run:
                raise ValueError(f"Run not found: {run_id}")
            
            test_spec = db.query(TestSpecModel).filter(TestSpecModel.id == run.test_id).first()
            if not test_spec:
                raise ValueError(f"Test spec not found: {run.test_id}")
            
            # Access all attributes we need while session is active
            test_name = test_spec.name
            test_plan_json = test_spec.plan_json
            browser_matrix = run.browser_matrix
            env_json = run.env_json
            
            # Update run status to running
            run.status = "running"
            run.started_at = datetime.utcnow()
            db.commit()
        
        logger.info("Executing test plan",
                   run_id=run_id,
                   test_name=test_name,
                   browser_count=len(browser_matrix))
        
        # Execute the test for each browser in the matrix
        results = []
        for browser_config in browser_matrix:
            try:
                logger.info("Starting browser execution",
                           run_id=run_id,
                           browser=browser_config)
                
                # Import here to avoid circular imports
                from app.runner.mcp_runner import execute_plan_sync
                
                browser_result = execute_plan_sync(
                    run_id=run_id,
                    plan=test_plan_json,
                    env=env_json,
                    browser=browser_config,
                    enable_vnc=run.enable_vnc,
                    user_id=run.created_by
                )
                
                results.append({
                    "browser": browser_config,
                    "status": "passed",
                    "result": browser_result
                })
                
                logger.info("Browser execution completed",
                           run_id=run_id,
                           browser=browser_config["family"],
                           status="passed")
                
            except Exception as e:
                logger.error("Browser execution failed",
                           run_id=run_id,
                           browser=browser_config["family"],
                           error=str(e))
                
                results.append({
                    "browser": browser_config,
                    "status": "failed",
                    "error": str(e)
                })
                
                # Publish browser failure event
                publish_event(f"runs:{run_id}", {
                    "event": "browser.failed",
                    "run_id": run_id,
                    "browser": browser_config,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        # Determine overall run status
        failed_browsers = [r for r in results if r["status"] == "failed"]
        overall_status = "failed" if failed_browsers else "passed"
        error_message = None
        
        if failed_browsers:
            error_message = f"Failed on {len(failed_browsers)} browser(s): " + \
                          ", ".join([r["browser"]["family"] for r in failed_browsers])
        
        # Update run status in database
        with next(get_db()) as db:
            run = db.query(RunModel).filter(RunModel.id == run_id).first()
            run.status = overall_status
            run.ended_at = datetime.utcnow()
            run.error = error_message
            db.commit()
        
        # Publish run completion event
        publish_event(f"runs:{run_id}", {
            "event": "run.completed",
            "run_id": run_id,
            "status": overall_status,
            "browser_results": results,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        logger.info("Test run execution completed",
                   run_id=run_id,
                   status=overall_status,
                   browser_count=len(results))
        
        return {
            "run_id": run_id,
            "status": overall_status,
            "browser_results": results,
            "error": error_message
        }
        
    except Exception as e:
        logger.error("Test run execution failed",
                    run_id=run_id,
                    error=str(e))
        
        # Update run status to failed in database
        try:
            with next(get_db()) as db:
                run = db.query(RunModel).filter(RunModel.id == run_id).first()
                if run:
                    run.status = "failed"
                    run.ended_at = datetime.utcnow()
                    run.error = str(e)
                    db.commit()
        except Exception as db_error:
            logger.error("Failed to update run status in database",
                        run_id=run_id,
                        error=str(db_error))
        
        # Publish run failure event
        publish_event(f"runs:{run_id}", {
            "event": "run.failed",
            "run_id": run_id,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        })
        
        raise


def cleanup_expired_runs() -> Dict[str, Any]:
    """
    Cleanup task to remove old run data and artifacts.
    This task should be scheduled to run periodically.
    
    Returns:
        Dictionary with cleanup results
    """
    logger.info("Starting cleanup of expired runs")
    
    # This is a placeholder for cleanup logic
    # In a real implementation, you would:
    # 1. Query for runs older than retention period
    # 2. Delete associated artifacts from S3
    # 3. Remove audit events
    # 4. Remove the run records
    
    return {
        "task": "cleanup_expired_runs",
        "status": "completed",
        "runs_cleaned": 0,
        "artifacts_deleted": 0
    }


def health_check() -> Dict[str, Any]:
    """
    Health check task for worker monitoring.
    
    Returns:
        Dictionary with health status
    """
    return {
        "task": "health_check",
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "worker_id": generate_ulid()
    }


@job('vnc_jobs', connection=get_redis_connection())
def start_vnc_session(session_id: str, initial_url: str) -> Dict[str, Any]:
    """
    Start a VNC session by opening a browser and navigating to the initial URL.
    This task runs on the VNC worker to provide visual feedback.
    
    Args:
        session_id: ID of the test session to start
        initial_url: URL to navigate to initially
        
    Returns:
        Dictionary with session start results
    """
    logger.info("Starting VNC session", session_id=session_id, url=initial_url)
    
    try:
        # Use asyncio to run Playwright
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        result = loop.run_until_complete(_start_playwright_session(session_id, initial_url))
        
        logger.info("VNC session started successfully", session_id=session_id)
        return result
        
    except Exception as e:
        logger.error("Failed to start VNC session", session_id=session_id, error=str(e))
        
        # Update session status to error
        with next(get_db()) as db:
            session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
            if session:
                session.status = "error"
                db.commit()
        
        return {
            "task": "start_vnc_session",
            "session_id": session_id,
            "status": "error",
            "error": str(e)
        }


async def _start_playwright_session(session_id: str, initial_url: str) -> Dict[str, Any]:
    """Start Playwright browser session."""
    
    # Get or create global Playwright instance
    if not hasattr(_start_playwright_session, 'playwright_instance'):
        _start_playwright_session.playwright_instance = await async_playwright().start()
    
    p = _start_playwright_session.playwright_instance
    
    # Launch browser with VNC display
    browser = await p.chromium.launch(
        headless=False,  # We want to see it in VNC
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage", 
            "--disable-gpu",
            "--window-size=1280,720",
            "--display=:99"  # Use VNC display
        ]
    )
    
    # Create context and page
    context = await browser.new_context(
        viewport={"width": 1280, "height": 720}
    )
    page = await context.new_page()
    
    # Navigate to initial URL
    await page.goto(initial_url)
    
    # Store browser reference for this session
    _playwright_sessions[session_id] = {
        "browser": browser,
        "context": context, 
        "page": page,
        "playwright": p
    }
    
    # Update session status in database
    with next(get_db()) as db:
        session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
        if session:
            session.status = "active"
            session.vnc_host = "localhost"  # VNC host
            session.vnc_port = 5900  # VNC port
            db.commit()
    
    return {
        "task": "start_vnc_session",
        "session_id": session_id,
        "status": "success",
        "url": initial_url,
        "vnc_url": "vnc://localhost:5900"
    }


@job('vnc_jobs', connection=get_redis_connection())
def stop_vnc_session(session_id: str) -> Dict[str, Any]:
    """
    Stop a VNC session by closing the browser and cleaning up resources.
    
    Args:
        session_id: ID of the test session to stop
        
    Returns:
        Dictionary with session stop results
    """
    logger.info("Stopping VNC session", session_id=session_id)
    
    try:
        # Get Playwright session
        session_data = _playwright_sessions.get(session_id)
        if session_data:
            # Use asyncio to close browser
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            loop.run_until_complete(_close_playwright_session(session_data))
            del _playwright_sessions[session_id]
        
        # Update session status in database
        with next(get_db()) as db:
            session = db.query(TestSessionModel).filter(TestSessionModel.id == session_id).first()
            if session:
                session.status = "stopped"
                db.commit()
        
        logger.info("VNC session stopped successfully", session_id=session_id)
        
        return {
            "task": "stop_vnc_session",
            "session_id": session_id,
            "status": "success"
        }
        
    except Exception as e:
        logger.error("Failed to stop VNC session", session_id=session_id, error=str(e))
        
        return {
            "task": "stop_vnc_session",
            "session_id": session_id,
            "status": "error",
            "error": str(e)
        }


async def _close_playwright_session(session_data: Dict[str, Any]) -> None:
    """Close Playwright browser session."""
    if "browser" in session_data:
        await session_data["browser"].close()


@job('vnc_jobs', connection=get_redis_connection())
def execute_session_task(session_id: str, task_id: str) -> Dict[str, Any]:
    """
    Execute a task in an active VNC session using MCP runner.
    
    Args:
        session_id: ID of the test session
        task_id: ID of the task to execute
        
    Returns:
        Dictionary with task execution results
    """
    logger.info("Executing session task", session_id=session_id, task_id=task_id)
    
    try:
        # Get task from database
        with next(get_db()) as db:
            task = db.query(SessionTaskModel).filter(SessionTaskModel.id == task_id).first()
            if not task:
                raise ValueError(f"Task not found: {task_id}")
        
        # Get Playwright session
        session_data = _playwright_sessions.get(session_id)
        if not session_data:
            raise ValueError(f"No active browser session for session: {session_id}")
        
        # Use asyncio to execute task with MCP
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        if task.mcp_tool:
            # Execute using MCP runner
            result = loop.run_until_complete(_execute_mcp_task(session_data, task))
        else:
            # Fallback to traditional task execution for backward compatibility
            result = loop.run_until_complete(_execute_playwright_task(session_data, task))
        
        # Update task status in database
        with next(get_db()) as db:
            task = db.query(SessionTaskModel).filter(SessionTaskModel.id == task_id).first()
            if task:
                task.status = "completed" if result["status"] == "success" else "failed"
                task.result = result
                task.executed_at = datetime.utcnow()
                if result["status"] == "error":
                    task.error_message = result.get("error", "Unknown error")
                db.commit()
        
        logger.info("Session task executed successfully", session_id=session_id, task_id=task_id)
        
        return result
        
    except Exception as e:
        logger.error("Failed to execute session task", session_id=session_id, task_id=task_id, error=str(e))
        
        # Update task status in database
        with next(get_db()) as db:
            task = db.query(SessionTaskModel).filter(SessionTaskModel.id == task_id).first()
            if task:
                task.status = "failed"
                task.error_message = str(e)
                task.executed_at = datetime.utcnow()
                db.commit()
        
        return {
            "task": "execute_session_task",
            "session_id": session_id,
            "task_id": task_id,
            "status": "error",
            "error": str(e)
        }


# Global store for Playwright browser sessions (in production, use Redis)
_playwright_sessions = {}


async def _execute_mcp_task(session_data: Dict[str, Any], task: SessionTaskModel) -> Dict[str, Any]:
    """
    Execute a task using MCP runner for enhanced automation capabilities.
    
    Args:
        session_data: Playwright session data (browser, context, page)
        task: Task model with MCP tool and arguments
        
    Returns:
        Dictionary with execution results
    """
    from app.runner.mcp_runner import MCPRunner
    from app.runner.artifacts import ArtifactStorage
    from app.schemas.compiled_plan import MCPToolCall
    
    try:
        # Create artifact storage for the session
        artifact_storage = ArtifactStorage(storage_type="local", base_path="/app/artifacts")
        
        # Create MCP runner using existing browser session
        runner = MCPRunner(artifact_storage)
        runner.browser = session_data["browser"]
        runner.context = session_data["context"]
        runner.page = session_data["page"]
        
        # Create MCP tool call from task
        mcp_tool_call = MCPToolCall(
            tool=task.mcp_tool,
            args=task.mcp_args or {}
        )
        
        # Execute the MCP tool
        result = await runner.execute_single_step(mcp_tool_call)
        
        return {
            "status": "success",
            "tool": task.mcp_tool,
            "args": task.mcp_args,
            "result": result
        }
        
    except Exception as e:
        logger.error("MCP task execution failed", task_id=task.id, error=str(e))
        return {
            "status": "error",
            "tool": task.mcp_tool,
            "args": task.mcp_args,
            "error": str(e)
        }


async def _execute_playwright_task(session_data: Dict[str, Any], task: SessionTaskModel) -> Dict[str, Any]:
    """
    Execute a specific browser automation task using Playwright.
    
    Args:
        session_data: Playwright session data (browser, context, page)
        task: Task model with execution details
        
    Returns:
        Dictionary with execution results
    """
    try:
        page = session_data["page"]
        
        if task.task_type == "navigate":
            await page.goto(task.value)
            return {"status": "success", "action": "navigate", "url": task.value}
        
        elif task.task_type == "click":
            if not task.selector:
                raise ValueError("Selector required for click task")
            element = await page.wait_for_selector(task.selector, timeout=10000)
            await element.click()
            return {"status": "success", "action": "click", "selector": task.selector}
        
        elif task.task_type == "type":
            if not task.selector or not task.value:
                raise ValueError("Selector and value required for type task")
            element = await page.wait_for_selector(task.selector, timeout=10000)
            await element.fill(task.value)
            return {"status": "success", "action": "type", "selector": task.selector, "text": task.value}
        
        elif task.task_type == "wait":
            wait_time = float(task.value) if task.value else 1.0
            await page.wait_for_timeout(wait_time * 1000)  # Playwright uses milliseconds
            return {"status": "success", "action": "wait", "duration": wait_time}
        
        elif task.task_type == "screenshot":
            screenshot_path = f"/app/artifacts/screenshot_{task.id}.png"
            await page.screenshot(path=screenshot_path)
            return {"status": "success", "action": "screenshot", "path": screenshot_path}
        
        elif task.task_type == "scroll":
            if task.selector:
                element = await page.wait_for_selector(task.selector, timeout=10000)
                await element.scroll_into_view_if_needed()
                return {"status": "success", "action": "scroll", "selector": task.selector}
            else:
                # Scroll page by value (pixels) or to bottom if no value
                scroll_amount = task.value if task.value else "document.body.scrollHeight"
                await page.evaluate(f"window.scrollTo(0, {scroll_amount});")
                return {"status": "success", "action": "scroll", "amount": scroll_amount}
        
        else:
            raise ValueError(f"Unknown task type: {task.task_type}")
            
    except Exception as e:
        return {"status": "error", "error": str(e)}


def execute_mcp_session(session_id: str) -> Dict[str, Any]:
    """Execute all MCP tasks in a session."""
    import asyncio
    from datetime import datetime
    from app.runner.mcp_runner import MCPRunner
    
    logger = get_logger()
    
    try:
        # Get database session  
        db = next(get_db())
        
        # Get the test session (for MCP sessions we use the TestSessionModel)
        session = db.execute(
            "SELECT * FROM test_sessions WHERE id = :session_id AND is_mcp = true",
            {"session_id": session_id}
        ).fetchone()
        
        if not session:
            raise ValueError(f"MCP Session {session_id} not found")
        
        # Update session status to running
        db.execute(
            "UPDATE test_sessions SET status = 'running', started_at = NOW() WHERE id = :session_id",
            {"session_id": session_id}
        )
        db.commit()
        
        # Get all MCP tasks for this session
        tasks = db.execute(
            "SELECT * FROM session_tasks WHERE session_id = :session_id ORDER BY \"order\"",
            {"session_id": session_id}
        ).fetchall()
        
        if not tasks:
            logger.info(f"No tasks found for MCP session {session_id}")
            db.execute(
                "UPDATE test_sessions SET status = 'completed', completed_at = NOW() WHERE id = :session_id",
                {"session_id": session_id}
            )
            db.commit()
            return {"status": "completed", "tasks": 0}
        
        logger.info(f"Executing MCP session {session_id} with {len(tasks)} tasks")
        
        # Execute tasks with MCP runner
        async def run_mcp_tasks():
            async with MCPRunner() as runner:
                for task in tasks:
                    try:
                        logger.info(f"Executing MCP task {task.id}: {task.mcp_tool}")
                        
                        # Update task status
                        db.execute(
                            "UPDATE session_tasks SET status = 'running', started_at = NOW() WHERE id = :task_id",
                            {"task_id": task.id}
                        )
                        db.commit()
                        
                        # Execute the MCP tool
                        import json
                        mcp_args = json.loads(task.mcp_args) if task.mcp_args else {}
                        result = await runner.execute_mcp_tool(task.mcp_tool, mcp_args)
                        
                        # Update task with result
                        db.execute(
                            "UPDATE session_tasks SET status = 'completed', completed_at = NOW(), result = :result WHERE id = :task_id",
                            {"task_id": task.id, "result": json.dumps(result)}
                        )
                        db.commit()
                        
                        logger.info(f"Completed MCP task {task.id}")
                        
                    except Exception as e:
                        logger.error(f"Error executing MCP task {task.id}: {e}")
                        db.execute(
                            "UPDATE session_tasks SET status = 'failed', completed_at = NOW(), error_message = :error WHERE id = :task_id",
                            {"task_id": task.id, "error": str(e)}
                        )
                        db.commit()
        
        # Run the async tasks
        asyncio.run(run_mcp_tasks())
        
        # Update session status
        db.execute(
            "UPDATE test_sessions SET status = 'completed', completed_at = NOW() WHERE id = :session_id",
            {"session_id": session_id}
        )
        db.commit()
        
        logger.info(f"Completed MCP session {session_id}")
        return {"status": "completed", "tasks": len(tasks)}
        
    except Exception as e:
        logger.error(f"Error executing MCP session {session_id}: {e}")
        try:
            db = next(get_db())
            db.execute(
                "UPDATE test_sessions SET status = 'failed', completed_at = NOW() WHERE id = :session_id",
                {"session_id": session_id}
            )
            db.commit()
        except:
            pass
        return {"status": "error", "error": str(e)}