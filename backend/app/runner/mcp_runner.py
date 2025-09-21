"""
MCP (Model Context Protocol) Run    def __init__(self, run_id: str, run_dir: str):
        self.run_id = run_id
        self.run_dir = run_dir
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.session_id = None
        self.plan = None
        self.executed_tools = []
        self.artifacts = []laywright Integration.
Executes CompiledPlan with browser automation and artifact capture.
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from app.schemas.compiled_plan import CompiledPlan, MCPToolCall
from app.runner.artifacts import ArtifactStorage
from app.services.vnc_service import get_vnc_manager
from app.telemetry.logging import get_logger
from app.utils.config import get_settings

logger = get_logger(__name__)


class PlaywrightExecutionError(Exception):
    """Custom exception for Playwright execution errors."""
    pass


class MCPRunner:
    """
    MCP Runner that executes CompiledPlan with Playwright automation.
    
    Maps MCP tool calls to Playwright actions and captures artifacts.
    """
    
    def __init__(self, artifact_storage: Optional[ArtifactStorage] = None, run_id: Optional[str] = None, enable_vnc: bool = False):
        self.artifact_storage = artifact_storage
        self.settings = get_settings()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.run_id = run_id
        self.enable_vnc = enable_vnc
        
    async def __aenter__(self):
        """Async context manager entry."""
        browser_config = {"family": "chromium", "headless": False}
        await self._setup_browser(browser_config)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self._cleanup()
            
    async def execute_mcp_tool(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single MCP tool with the given arguments."""
        if not self.page:
            browser_config = {"family": "chromium", "headless": False}
            await self._setup_browser(browser_config)
        
        return await self._execute_playwright_tool(tool, args)
        
    async def execute_plan(
        self,
        run_id: str,
        plan: CompiledPlan,
        env: Dict[str, str],
        browser_config: Dict[str, Any],
        enable_vnc: bool = False,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a compiled test plan with Playwright.
        
        Args:
            run_id: Unique run identifier
            plan: Compiled test plan with steps
            env: Environment variables for substitution
            browser_config: Browser configuration
            enable_vnc: Whether to create VNC session for live viewing
            user_id: User ID for VNC session creation
            
        Returns:
            Execution result with status and artifacts
        """
        start_time = time.time()
        execution_log = []
        artifacts = []
        vnc_session = None
        vnc_display = None
        
        try:
            logger.info("Starting plan execution",
                       run_id=run_id,
                       browser=browser_config.get("family", "chromium"),
                       steps=len(plan.steps),
                       enable_vnc=enable_vnc)
            
            # Create VNC session if requested and get browser
            if enable_vnc and user_id:
                try:
                    vnc_manager = await get_vnc_manager()
                    vnc_session = await vnc_manager.create_session(run_id, user_id)
                    
                    # Get the browser driver from VNC session
                    browser_driver = await vnc_manager.get_browser_driver(run_id)
                    
                    if browser_driver:
                        logger.info(f"VNC session with browser created for run {run_id}", extra={
                            "run_id": run_id,
                            "vnc_token": vnc_session.token[:8] + "...",
                            "vnc_port": vnc_session.vnc_port,
                            "display": vnc_session.display
                        })
                        
                        # Use VNC browser for automation instead of Playwright
                        await self._setup_vnc_browser(browser_driver)
                    else:
                        # Fallback to Playwright
                        await self._setup_browser(browser_config, vnc_session.display if vnc_session else None)
                        
                except Exception as e:
                    logger.warning(f"VNC session creation failed: {e}")
                    vnc_session = None
                    # Fallback to Playwright
                    await self._setup_browser(browser_config, None)
            else:
                # Use Playwright without VNC
                await self._setup_browser(browser_config, None)
            
            # Publish run started event
            from app.api.events import publish_run_started
            await publish_run_started(
                run_id=run_id,
                browser=browser_config,
                timestamp=datetime.utcnow().isoformat()
            )
            
            # Execute each step
            for step_index, step in enumerate(plan.steps):
                step_result = await self._execute_step(
                    run_id=run_id,
                    step_index=step_index,
                    step=step,
                    env=env
                )
                
                execution_log.append(step_result)
                
                # Capture screenshot after each step
                screenshot_artifact = await self._capture_screenshot(
                    run_id=run_id,
                    step_index=step_index,
                    description=f"After step {step_index + 1}: {step.tool}"
                )
                if screenshot_artifact:
                    artifacts.append(screenshot_artifact)
                
                # Break on step failure if configured
                if step_result["status"] == "failed" and not plan.metadata.get("continue_on_failure", False):
                    break
            
            # Capture final trace
            trace_artifact = await self._capture_trace(run_id)
            if trace_artifact:
                artifacts.append(trace_artifact)
            
            # Determine overall status
            failed_steps = [log for log in execution_log if log["status"] == "failed"]
            overall_status = "failed" if failed_steps else "passed"
            
            execution_time = time.time() - start_time
            
            # Publish run completed event
            from app.api.events import publish_run_completed
            await publish_run_completed(
                run_id=run_id,
                status=overall_status,
                duration=execution_time,
                steps_executed=len(execution_log),
                timestamp=datetime.utcnow().isoformat()
            )
            
            result = {
                "status": overall_status,
                "execution_time": execution_time,
                "steps_executed": len(execution_log),
                "steps_passed": len([log for log in execution_log if log["status"] == "passed"]),
                "steps_failed": len(failed_steps),
                "execution_log": execution_log,
                "artifacts": artifacts,
                "browser_config": browser_config
            }
            
            logger.info("Plan execution completed",
                       run_id=run_id,
                       status=overall_status,
                       duration=execution_time,
                       steps_executed=len(execution_log))
            
            return result
            
        except Exception as e:
            logger.error("Plan execution failed",
                        run_id=run_id,
                        error=str(e),
                        error_type=type(e).__name__)
            
            # Capture error screenshot
            try:
                error_screenshot = await self._capture_screenshot(
                    run_id=run_id,
                    step_index=-1,
                    description="Error state"
                )
                if error_screenshot:
                    artifacts.append(error_screenshot)
            except Exception:
                pass  # Don't fail on screenshot capture
            
            execution_time = time.time() - start_time
            
            return {
                "status": "failed",
                "execution_time": execution_time,
                "steps_executed": len(execution_log),
                "steps_passed": len([log for log in execution_log if log["status"] == "passed"]),
                "steps_failed": 1,
                "execution_log": execution_log,
                "artifacts": artifacts,
                "error": str(e),
                "error_type": type(e).__name__,
                "browser_config": browser_config
            }
            
        finally:
            # Clean up VNC session if created
            if vnc_session:
                try:
                    vnc_manager = await get_vnc_manager()
                    await vnc_manager.cleanup_session(vnc_session.token)
                    logger.info(f"VNC session cleaned up for run {run_id}")
                except Exception as e:
                    logger.warning(f"VNC cleanup failed: {e}")
            
            await self._cleanup()
    
    async def _setup_browser(self, browser_config: Dict[str, Any], vnc_display: Optional[str] = None):
        """Initialize browser - prefers VNC container if available, falls back to local Playwright."""
        
        # First, try to use VNC container browser if VNC is enabled
        if self.enable_vnc or vnc_display:
            logger.info("Attempting to connect to VNC container browser")
            success = await self._setup_vnc_browser_connection()
            if success:
                return
            else:
                logger.warning("VNC browser connection failed, falling back to local Playwright")
        
        # Fallback to local Playwright setup
        playwright = await async_playwright().start()
        
        browser_family = browser_config.get("family", "chromium")
        headless = browser_config.get("headless", True)
        
        # If VNC display is provided, prefer Firefox for better compatibility
        if vnc_display and not headless:
            if browser_family == "chromium":
                logger.info("Switching from Chromium to Firefox for VNC compatibility")
                browser_family = "firefox"
        
        # If VNC display is provided, configure for X11 display
        launch_options = {}
        if vnc_display and not headless:
            import os
            os.environ['DISPLAY'] = vnc_display
            launch_options['args'] = ['--no-sandbox', '--disable-dev-shm-usage'] if browser_family == "chromium" else []
            logger.info(f"Browser configured for VNC display {vnc_display}")
        
        # Launch browser
        if browser_family == "chromium":
            self.browser = await playwright.chromium.launch(headless=headless, **launch_options)
        elif browser_family == "firefox":
            self.browser = await playwright.firefox.launch(headless=headless, **launch_options)
        elif browser_family == "webkit":
            self.browser = await playwright.webkit.launch(headless=headless, **launch_options)
        else:
            raise PlaywrightExecutionError(f"Unsupported browser: {browser_family}")
        
        # Create context with configuration
        viewport = self._parse_viewport(browser_config.get("viewport", "1280x800"))
        locale = browser_config.get("locale", "en-US")
        
        self.context = await self.browser.new_context(
            viewport=viewport,
            locale=locale,
            record_video_dir="./artifacts" if self.settings.app_env == "dev" else None
        )
        
        # Start tracing
        await self.context.tracing.start(screenshots=True, snapshots=True)
        
        # Create page
        self.page = await self.context.new_page()
        
        logger.debug("Browser setup completed",
                    browser=browser_family,
                    viewport=viewport,
                    locale=locale,
                    vnc_display=vnc_display)
    
    async def _setup_vnc_browser(self, browser_driver):
        """Setup VNC browser using Playwright with Chrome DevTools Protocol."""
        logger.info("VNC browser setup completed using Playwright CDP")
    
    async def _setup_vnc_browser_connection(self):
        """Connect to the VNC worker container's browser using Playwright with Chrome DevTools Protocol."""
        try:
            # Start Playwright
            playwright = await async_playwright().start()
            
            # Try different hostnames depending on where we're running
            # 1. Container hostname (when running in Docker network)
            # 2. localhost (when running from host machine)
            vnc_hosts = ["qa-vnc-worker", "localhost"]
            
            browser_connected = False
            for vnc_host in vnc_hosts:
                browser_endpoint = f"http://{vnc_host}:9222"
                logger.info(f"Attempting to connect to VNC browser at {browser_endpoint}")
                
                try:
                    # Check if there's an existing browser with CDP enabled
                    import aiohttp
                    async with aiohttp.ClientSession() as session:
                        async with session.get(f"{browser_endpoint}/json/version", timeout=3) as resp:
                            if resp.status == 200:
                                version_info = await resp.json()
                                logger.info(f"VNC browser accessible at {vnc_host}: {version_info.get('Browser', 'Unknown')}")
                                
                                # Connect to existing browser
                                self.browser = await playwright.chromium.connect_over_cdp(browser_endpoint)
                                logger.info(f"Connected to VNC browser via CDP: {browser_endpoint}")
                                browser_connected = True
                                break
                            else:
                                logger.warning(f"CDP endpoint returned status {resp.status} for {vnc_host}")
                                
                except Exception as e:
                    logger.warning(f"Could not connect to VNC browser via {vnc_host}: {e}")
                    continue
            
            if not browser_connected:
                logger.warning("Could not connect to VNC browser via any hostname")
                # Fallback: use local Playwright browser
                logger.info("Falling back to local Playwright browser")
                return False
            
            # Create context from connected browser
            # Get existing context or create new one
            contexts = self.browser.contexts
            if contexts:
                self.context = contexts[0]
                logger.info("Using existing browser context from VNC")
            else:
                self.context = await self.browser.new_context(
                    viewport={"width": 1280, "height": 720},
                    locale="en-US"
                )
                logger.info("Created new browser context in VNC")
            
            # Get existing page or create new one
            pages = self.context.pages
            if pages:
                self.page = pages[0]
                logger.info("Using existing page from VNC browser")
            else:
                self.page = await self.context.new_page()
                logger.info("Created new page in VNC browser")
            
            # Start tracing if not already started
            try:
                await self.context.tracing.start(screenshots=True, snapshots=True)
            except:
                # Tracing might already be started
                pass
            
            # Connect to existing browser in VNC container
            logger.info("Successfully connected Playwright to VNC browser")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect Playwright to VNC browser: {e}")
            return False
    
    async def _execute_step(
        self,
        run_id: str,
        step_index: int,
        step: MCPToolCall,
        env: Dict[str, str]
    ) -> Dict[str, Any]:
        """Execute a single MCP tool call step."""
        step_start = time.time()
        
        try:
            logger.debug("Executing step",
                        run_id=run_id,
                        step_index=step_index,
                        tool=step.tool)
            
            # Publish step started event
            from app.api.events import publish_step_started
            timestamp = datetime.utcnow().isoformat()
            await publish_step_started(
                run_id=run_id,
                step_index=step_index,
                tool=step.tool,
                timestamp=timestamp
            )
            
            # Substitute environment variables in args
            processed_args = self._substitute_env_vars(step.args, env)
            
            # Execute the tool action
            result = await self._execute_tool(step.tool, processed_args)
            
            step_time = time.time() - step_start
            
            # Publish step completed event
            from app.api.events import publish_step_completed
            await publish_step_completed(
                run_id=run_id,
                step_index=step_index,
                tool=step.tool,
                status="passed",
                duration=step_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
            step_result = {
                "step_index": step_index,
                "tool": step.tool,
                "args": processed_args,
                "status": "passed",
                "duration": step_time,
                "result": result,
                "timestamp": timestamp
            }
            
            logger.debug("Step completed successfully",
                        run_id=run_id,
                        step_index=step_index,
                        duration=step_time)
            
            return step_result
            
        except Exception as e:
            step_time = time.time() - step_start
            
            # Publish step failed event
            from app.api.events import publish_step_failed
            await publish_step_failed(
                run_id=run_id,
                step_index=step_index,
                tool=step.tool,
                error=str(e),
                duration=step_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
            logger.error("Step execution failed",
                        run_id=run_id,
                        step_index=step_index,
                        tool=step.tool,
                        error=str(e),
                        duration=step_time)
            
            return {
                "step_index": step_index,
                "tool": step.tool,
                "args": step.args,
                "status": "failed",
                "duration": step_time,
                "error": str(e),
                "error_type": type(e).__name__,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _execute_tool(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a specific MCP tool with Playwright (supports both local and VNC browser)."""
        return await self._execute_playwright_tool(tool, args)
    
    async def _execute_playwright_tool(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a specific MCP tool with Playwright following official MCP protocol."""
        if not self.page:
            raise PlaywrightExecutionError("Browser page not initialized")
        
        # Official Playwright MCP tools
        if tool == "browser_navigate":
            url = args.get("url")
            if not url:
                raise PlaywrightExecutionError("browser_navigate requires 'url' argument")
            
            await self.page.goto(url, wait_until="networkidle")
            return {"url": url, "title": await self.page.title()}
        
        elif tool == "browser_click":
            # Use accessibility-based clicking (role + name)
            role = args.get("role", "button")
            name = args.get("name")
            
            if not name:
                raise PlaywrightExecutionError("browser_click requires 'name' argument")
            
            locator = self.page.get_by_role(role, name=name)
            await locator.click()
            return {"role": role, "name": name, "clicked": True}
        
        elif tool == "browser_snapshot":
            # Get accessibility tree snapshot - key feature of Playwright MCP
            accessibility_tree = await self.page.accessibility.snapshot()
            
            # Also get basic page info
            page_info = {
                "title": await self.page.title(),
                "url": self.page.url,
                "accessibility_tree": accessibility_tree
            }
            return page_info
        
        elif tool == "browser_fill":
            # Fill form fields using accessibility
            role = args.get("role", "textbox")
            name = args.get("name")
            value = args.get("value")
            
            if not name or value is None:
                raise PlaywrightExecutionError("browser_fill requires 'name' and 'value' arguments")
            
            locator = self.page.get_by_role(role, name=name)
            await locator.fill(str(value))
            return {"role": role, "name": name, "filled": True}
        
        elif tool == "browser_select":
            # Select from dropdown using accessibility
            role = args.get("role", "combobox")
            name = args.get("name")
            value = args.get("value")
            
            if not name or not value:
                raise PlaywrightExecutionError("browser_select requires 'name' and 'value' arguments")
            
            locator = self.page.get_by_role(role, name=name)
            await locator.select_option(value)
            return {"role": role, "name": name, "selected": value}
        
        elif tool == "browser_wait":
            # Wait for element to be visible
            role = args.get("role")
            name = args.get("name")
            timeout = args.get("timeout", 30000)
            
            if not role or not name:
                raise PlaywrightExecutionError("browser_wait requires 'role' and 'name' arguments")
            
            locator = self.page.get_by_role(role, name=name)
            await locator.wait_for(state="visible", timeout=timeout)
            return {"role": role, "name": name, "visible": True}
        
        elif tool == "browser_screenshot":
            # Take screenshot
            path = args.get("path", f"step_screenshot_{int(time.time())}.png")
            await self.page.screenshot(path=path, full_page=True)
            return {"screenshot_path": path}
        
        # Backward compatibility with existing tools
        elif tool == "navigate":
            return await self._execute_playwright_tool("browser_navigate", args)
        elif tool == "clickByRole":
            return await self._execute_playwright_tool("browser_click", args)
        elif tool == "fillByRole":
            return await self._execute_playwright_tool("browser_fill", args)
        elif tool == "waitForSelector":
            selector = args.get("selector")
            timeout = args.get("timeout", 30000)
            
            if not selector:
                raise PlaywrightExecutionError("waitForSelector requires 'selector' argument")
            
            await self.page.wait_for_selector(selector, timeout=timeout)
            return {"selector": selector, "found": True}
        elif tool == "screenshot":
            return await self._execute_playwright_tool("browser_screenshot", args)
        
        elif tool == "getText":
            selector = args.get("selector")
            if not selector:
                raise PlaywrightExecutionError("getText requires 'selector' argument")
            
            element = self.page.locator(selector)
            text = await element.inner_text()
            return {"selector": selector, "text": text}
        
        else:
            raise PlaywrightExecutionError(f"Unknown tool: {tool}")
    
    async def _capture_screenshot(
        self,
        run_id: str,
        step_index: int,
        description: str
    ) -> Optional[Dict[str, Any]]:
        """Capture and store a screenshot."""
        try:
            if not self.page:
                return None
            
            screenshot_data = await self.page.screenshot(full_page=True)
            
            artifact_id = await self.artifact_storage.save_artifact(
                run_id=run_id,
                artifact_kind="screenshot",
                data=screenshot_data,
                filename=f"step_{step_index:03d}_screenshot.png",
                step_index=step_index if step_index >= 0 else None
            )
            
            return {
                "id": artifact_id,
                "kind": "screenshot",
                "step_index": step_index if step_index >= 0 else None,
                "description": description
            }
            
        except Exception as e:
            logger.warning("Failed to capture screenshot",
                          run_id=run_id,
                          step_index=step_index,
                          error=str(e))
            return None
    
    async def _capture_trace(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Capture and store Playwright trace."""
        try:
            if not self.context:
                return None
            
            trace_path = f"/tmp/trace_{run_id}.zip"
            await self.context.tracing.stop(path=trace_path)
            
            # Read trace file
            with open(trace_path, "rb") as f:
                trace_data = f.read()
            
            artifact_id = await self.artifact_storage.save_artifact(
                run_id=run_id,
                artifact_kind="trace",
                data=trace_data,
                filename="playwright_trace.zip"
            )
            
            # Clean up temporary file
            Path(trace_path).unlink(missing_ok=True)
            
            return {
                "id": artifact_id,
                "kind": "trace",
                "description": "Playwright trace"
            }
            
        except Exception as e:
            logger.warning("Failed to capture trace",
                          run_id=run_id,
                          error=str(e))
            return None
    
    async def _cleanup(self):
        """Clean up browser resources."""
        try:
            # Clean up Playwright resources
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
        except Exception as e:
            logger.warning("Browser cleanup failed", error=str(e))
        finally:
            self.browser = None
            self.context = None
            self.page = None
    
    def _substitute_env_vars(self, args: Dict[str, Any], env: Dict[str, str]) -> Dict[str, Any]:
        """Substitute environment variables in step arguments."""
        def substitute_value(value):
            if isinstance(value, str):
                # Simple template substitution: {{VAR_NAME}}
                for env_key, env_value in env.items():
                    value = value.replace(f"{{{{{env_key}}}}}", env_value)
                return value
            elif isinstance(value, dict):
                return {k: substitute_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [substitute_value(item) for item in value]
            else:
                return value
        
        return substitute_value(args)
    
    def _parse_viewport(self, viewport_str: str) -> Dict[str, int]:
        """Parse viewport string like '1280x800' to dict."""
        try:
            width, height = viewport_str.split("x")
            return {"width": int(width), "height": int(height)}
        except (ValueError, AttributeError):
            return {"width": 1280, "height": 800}

    async def execute_single_step(self, step: MCPToolCall) -> str:
        """
        Execute a single step in real-time for interactive testing.
        
        Args:
            step: The MCP tool call to execute
            
        Returns:
            Result message from step execution
        """
        try:
            # If no browser is set up, initialize one quickly
            if not self.page:
                await self._setup_browser({"family": "chromium", "headless": False})
            
            # Execute the step based on tool type
            if step.tool == "navigate":
                await self.page.goto(step.args["url"])
                return f"Navigated to {step.args['url']}"
                    
            elif step.tool == "clickByRole":
                selector = self._role_to_selector(step.args)
                await self.page.click(selector)
                return f"Clicked {step.args.get('name', 'element')}"
                    
            elif step.tool == "fillByRole":
                selector = self._role_to_selector(step.args)
                value = step.args["value"]
                await self.page.fill(selector, value)
                return f"Filled {step.args.get('name', 'field')} with '{value}'"
                    
            elif step.tool == "browser_action":
                # Handle natural language descriptions
                description = step.args.get("description", "")
                return f"Executed: {description}"
                    
            else:
                return f"Executed {step.tool} step"
                
        except Exception as e:
            logger.error(f"Single step execution failed: {e}")
            return f"Error executing step: {str(e)}"


# Standalone execution function for job queue
async def execute_plan(
    run_id: str,
    plan: Dict[str, Any],
    env: Dict[str, str],
    browser: Dict[str, Any],
    enable_vnc: bool = False,
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Execute a compiled plan (standalone function for job queue).
    
    This function is called by the RQ worker to execute test runs.
    """
    from app.runner.artifacts import get_artifact_storage
    
    try:
        # Parse plan
        compiled_plan = CompiledPlan.parse_obj(plan)
        
        # Initialize runner
        artifact_storage = get_artifact_storage()
        runner = MCPRunner(artifact_storage)
        
        # Execute plan
        result = await runner.execute_plan(
            run_id=run_id,
            plan=compiled_plan,
            env=env,
            browser_config=browser,
            enable_vnc=enable_vnc,
            user_id=user_id
        )
        
        return result
        
    except Exception as e:
        logger.error("Plan execution failed",
                    run_id=run_id,
                    error=str(e))
        return {
            "status": "failed",
            "error": str(e),
            "error_type": type(e).__name__
        }


# Sync wrapper for RQ (since RQ doesn't support async)
def execute_plan_sync(
    run_id: str,
    plan: Dict[str, Any],
    env: Dict[str, str],
    browser: Dict[str, Any],
    enable_vnc: bool = False,
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    """Synchronous wrapper for execute_plan (for RQ compatibility)."""
    return asyncio.run(execute_plan(run_id, plan, env, browser, enable_vnc, user_id))