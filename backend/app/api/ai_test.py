"""
Test endpoint to verify AI functionality without authentication.
"""

from fastapi import APIRouter, HTTPException
from app.ai.groq_client import quick_completion
from app.ai.agents import TestValidationAgent, ErrorAnalysisAgent
from app.schemas.compiled_plan import CompiledPlan

router = APIRouter(prefix="/ai-test", tags=["ai-test"])

@router.get("/status")
async def ai_status():
    """Check AI service status."""
    try:
        response = await quick_completion(
            "Respond with: AI_TEST_SUCCESS",
            "You are a test assistant. Respond exactly as requested."
        )
        
        return {
            "status": "operational",
            "groq_response": response.strip(),
            "groq_working": "AI_TEST_SUCCESS" in response
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "groq_working": False
        }

@router.post("/validate-test")
async def test_validation():
    """Test the AI validation agent."""
    try:
        # Create a simple test plan
        test_plan = CompiledPlan(
            schema="compiled_plan@1",
            steps=[
                {"tool": "navigate", "args": {"url": "https://example.com"}},
                {"tool": "clickByRole", "args": {"role": "button", "name": "Submit"}}
            ],
            assertions=[],
            meta={}
        )
        
        agent = TestValidationAgent()
        analysis = await agent.validate_test_plan(test_plan, "AI Test Plan")
        
        return {
            "status": "success",
            "analysis": analysis
        }
    except Exception as e:
        return {
            "status": "error", 
            "error": str(e)
        }

@router.post("/analyze-error")
async def test_error_analysis():
    """Test the AI error analysis agent."""
    try:
        agent = ErrorAnalysisAgent()
        analysis = await agent.analyze_failure(
            test_name="AI Test Failure",
            error_message="Element not found: button[data-testid='submit']",
            test_plan=None,
            browser_info={"family": "chromium"},
            runtime_env={"timeout": "30s"}
        )
        
        return {
            "status": "success",
            "analysis": analysis
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }