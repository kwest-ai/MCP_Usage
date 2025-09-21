"""
AI agents for intelligent test validation and error analysis.
"""

import json
from typing import Dict, Any, List, Optional
from app.ai.groq_client import quick_completion
from app.schemas.compiled_plan import CompiledPlan
from app.telemetry.logging import get_logger

logger = get_logger(__name__)


class TestValidationAgent:
    """AI agent for validating test plans and catching common mistakes."""
    
    SYSTEM_PROMPT = """You are an expert QA automation engineer analyzing test plans for web applications. 
Your job is to review test specifications and identify potential issues, improvements, and best practices.

Focus on:
1. Missing error handling and edge cases
2. Incomplete test coverage (happy path vs negative scenarios)
3. Hard-coded values that should be parameterized
4. Performance concerns (long waits, inefficient selectors)
5. Accessibility and usability issues
6. Security considerations (credential handling, data exposure)
7. Maintainability and reliability improvements

Provide constructive, actionable feedback in JSON format with:
- severity: "critical", "warning", "suggestion"
- category: "logic", "performance", "security", "maintainability", "coverage"
- message: Clear description of the issue
- suggestion: Specific improvement recommendation
- line_ref: Reference to specific step if applicable

Be concise but thorough. Only flag genuine issues, not stylistic preferences."""

    async def validate_test_plan(self, test_plan: CompiledPlan, test_name: str) -> Dict[str, Any]:
        """
        Validate a test plan and return analysis results.
        
        Args:
            test_plan: The compiled test plan to validate
            test_name: Name of the test for context
            
        Returns:
            Dictionary with validation results and suggestions
        """
        logger.info("Validating test plan with AI", test_name=test_name, steps_count=len(test_plan.steps))
        
        # Convert test plan to a readable format for the AI
        test_description = self._format_test_for_analysis(test_plan, test_name)
        
        prompt = f"""
Analyze this web automation test plan for potential issues:

Test Name: {test_name}

Test Steps:
{test_description}

Provide analysis in this JSON format:
{{
  "overall_score": 85,
  "issues": [
    {{
      "severity": "warning",
      "category": "coverage",
      "message": "Test only covers happy path",
      "suggestion": "Add negative test cases for invalid inputs",
      "step_ref": 2
    }}
  ],
  "suggestions": [
    {{
      "category": "reliability", 
      "message": "Consider adding explicit waits for dynamic content"
    }}
  ],
  "security_concerns": [],
  "accessibility_notes": []
}}

Only return valid JSON.
"""
        
        try:
            response = await quick_completion(prompt, self.SYSTEM_PROMPT)
            # Parse the JSON response
            analysis = json.loads(response.strip())
            
            logger.info("Test validation completed", 
                       test_name=test_name,
                       overall_score=analysis.get("overall_score", 0),
                       issues_count=len(analysis.get("issues", [])))
            
            return analysis
            
        except json.JSONDecodeError as e:
            logger.error("Failed to parse AI validation response", error=str(e), response=response[:200])
            return {
                "overall_score": 50,
                "issues": [{
                    "severity": "warning",
                    "category": "system",
                    "message": "AI validation failed - manual review recommended",
                    "suggestion": "Review test plan manually for potential issues"
                }],
                "suggestions": [],
                "security_concerns": [],
                "accessibility_notes": []
            }
        except Exception as e:
            logger.error("Test validation failed", error=str(e))
            return {
                "overall_score": 0,
                "issues": [{
                    "severity": "critical",
                    "category": "system",
                    "message": f"Validation system error: {str(e)}",
                    "suggestion": "Check AI service configuration"
                }],
                "suggestions": [],
                "security_concerns": [],
                "accessibility_notes": []
            }
    
    def _format_test_for_analysis(self, test_plan: CompiledPlan, test_name: str) -> str:
        """Format the test plan in a readable way for AI analysis."""
        lines = []
        
        for i, step in enumerate(test_plan.steps, 1):
            # Handle both MCPToolCall objects and plain dictionaries
            if hasattr(step, 'tool'):
                tool = step.tool
                args = step.args
            elif isinstance(step, dict):
                tool = step.get("tool", "unknown")
                args = step.get("args", {})
            else:
                tool = "unknown"
                args = {}
            
            # Format args in a readable way
            args_str = ", ".join([f"{k}={v}" for k, v in args.items()])
            lines.append(f"{i}. {tool}({args_str})")
        
        if test_plan.assertions:
            lines.append("\nAssertions:")
            for i, assertion in enumerate(test_plan.assertions, 1):
                lines.append(f"  {i}. {assertion}")
        
        return "\n".join(lines)


class ErrorAnalysisAgent:
    """AI agent for analyzing test run failures and providing smart suggestions."""
    
    SYSTEM_PROMPT = """You are an expert QA automation engineer specializing in debugging test failures.
Analyze test failure information and provide actionable insights for resolution.

Focus on:
1. Root cause identification
2. Environment-specific issues
3. Timing and race conditions  
4. Selector and locator problems
5. Data-related failures
6. Infrastructure issues
7. Test flakiness patterns

Provide analysis in JSON format with:
- root_cause: Most likely cause category
- confidence: 0-100 confidence in the analysis
- resolution_steps: Ordered list of steps to try
- prevention_tips: How to avoid similar issues
- related_patterns: Known patterns this failure matches"""

    async def analyze_failure(
        self,
        test_name: str,
        error_message: str,
        test_plan: Optional[CompiledPlan] = None,
        browser_info: Optional[Dict] = None,
        runtime_env: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Analyze a test failure and provide intelligent suggestions.
        
        Args:
            test_name: Name of the failed test
            error_message: The error message from the failure
            test_plan: Optional test plan for context
            browser_info: Optional browser configuration
            runtime_env: Optional runtime environment details
            
        Returns:
            Dictionary with failure analysis and resolution suggestions
        """
        logger.info("Analyzing test failure with AI", test_name=test_name)
        
        # Build context for the AI
        context_parts = [f"Test: {test_name}", f"Error: {error_message}"]
        
        if browser_info:
            context_parts.append(f"Browser: {browser_info}")
        
        if runtime_env:
            context_parts.append(f"Environment: {runtime_env}")
        
        if test_plan:
            test_description = self._format_test_context(test_plan)
            context_parts.append(f"Test Steps:\n{test_description}")
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""
Analyze this test automation failure:

{context}

Provide analysis in this JSON format:
{{
  "root_cause": "selector_issue|timing_issue|environment_issue|data_issue|infrastructure_issue|test_logic_issue",
  "confidence": 85,
  "summary": "Brief description of what likely went wrong",
  "resolution_steps": [
    "1. Check if the target element selector is still valid",
    "2. Add explicit wait for element to be clickable",
    "3. Verify test data is properly set up"
  ],
  "prevention_tips": [
    "Use more robust selectors (data-testid over CSS classes)",
    "Add proper wait conditions for dynamic content"
  ],
  "related_patterns": [
    "Dynamic content loading without proper waits",
    "Flaky selectors in SPA applications"
  ],
  "estimated_fix_time": "15-30 minutes"
}}

Only return valid JSON.
"""
        
        try:
            response = await quick_completion(prompt, self.SYSTEM_PROMPT)
            analysis = json.loads(response.strip())
            
            logger.info("Failure analysis completed",
                       test_name=test_name,
                       root_cause=analysis.get("root_cause"),
                       confidence=analysis.get("confidence", 0))
            
            return analysis
            
        except Exception as e:
            logger.error("Failure analysis failed", error=str(e))
            return {
                "root_cause": "unknown",
                "confidence": 0,
                "summary": "AI analysis failed - manual investigation needed",
                "resolution_steps": [
                    "Review error message manually",
                    "Check browser developer tools",
                    "Verify test environment setup"
                ],
                "prevention_tips": [],
                "related_patterns": [],
                "estimated_fix_time": "Manual investigation required"
            }
    
    def _format_test_context(self, test_plan: CompiledPlan) -> str:
        """Format test plan context for failure analysis."""
        lines = []
        for i, step in enumerate(test_plan.steps, 1):
            # Handle both MCPToolCall objects and plain dictionaries
            if hasattr(step, 'tool'):
                tool = step.tool
                args = step.args
            elif isinstance(step, dict):
                tool = step.get("tool", "unknown") 
                args = step.get("args", {})
            else:
                tool = "unknown"
                args = {}
                
            lines.append(f"{i}. {tool}: {args}")
        return "\n".join(lines)


class TestGenerationAgent:
    """AI agent for generating intelligent test scenarios and improvements."""
    
    SYSTEM_PROMPT = """You are an expert QA automation engineer who specializes in creating comprehensive test scenarios.
Help generate thorough test plans that cover edge cases, error conditions, and user workflows.

Focus on:
1. Complete user journey coverage
2. Error handling and edge cases
3. Cross-browser compatibility considerations
4. Accessibility requirements
5. Performance implications
6. Security test scenarios
7. Data validation tests

Generate practical, executable test scenarios."""

    async def suggest_additional_tests(
        self,
        existing_test: CompiledPlan,
        test_name: str,
        context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Suggest additional test scenarios based on an existing test.
        
        Args:
            existing_test: The current test plan
            test_name: Name of the existing test
            context: Optional context about the application being tested
            
        Returns:
            List of suggested test scenarios
        """
        logger.info("Generating test suggestions with AI", test_name=test_name)
        
        test_description = self._format_test_for_enhancement(existing_test, test_name)
        
        prompt = f"""
Based on this existing test, suggest additional test scenarios that would improve coverage:

Current Test: {test_name}
{test_description}

{f"Application Context: {context}" if context else ""}

Suggest 3-5 additional test scenarios in this JSON format:
{{
  "suggestions": [
    {{
      "name": "Login with Invalid Credentials",
      "category": "negative_testing",
      "priority": "high",
      "description": "Test error handling for wrong username/password",
      "rationale": "Ensures proper error messages and security",
      "estimated_effort": "low"
    }},
    {{
      "name": "Login with Network Timeout",
      "category": "error_handling", 
      "priority": "medium",
      "description": "Test behavior when authentication service is slow",
      "rationale": "Verifies timeout handling and user feedback",
      "estimated_effort": "medium"
    }}
  ]
}}

Only return valid JSON.
"""
        
        try:
            response = await quick_completion(prompt, self.SYSTEM_PROMPT)
            result = json.loads(response.strip())
            
            suggestions = result.get("suggestions", [])
            logger.info("Test suggestions generated", 
                       test_name=test_name,
                       suggestions_count=len(suggestions))
            
            return suggestions
            
        except Exception as e:
            logger.error("Test generation failed", error=str(e))
            return []
    
    def _format_test_for_enhancement(self, test_plan: CompiledPlan, test_name: str) -> str:
        """Format test plan for enhancement suggestions."""
        lines = [f"Steps:"]
        for i, step in enumerate(test_plan.steps, 1):
            # Handle both MCPToolCall objects and plain dictionaries
            if hasattr(step, 'tool'):
                tool = step.tool
                args = step.args
            elif isinstance(step, dict):
                tool = step.get("tool", "unknown")
                args = step.get("args", {})
            else:
                tool = "unknown"
                args = {}
                
            lines.append(f"  {i}. {tool}({args})")
        
        if test_plan.assertions:
            lines.append("Assertions:")
            for assertion in test_plan.assertions:
                lines.append(f"  - {assertion}")
        
        return "\n".join(lines)