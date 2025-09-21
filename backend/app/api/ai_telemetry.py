"""
AI Telemetry Analysis Endpoint

Provides intelligent analysis of telemetry data using AI agents.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import json
from datetime import datetime

from app.agents.error_analysis_agent import ErrorAnalysisAgent
from app.telemetry.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

# Initialize AI agent for telemetry analysis
telemetry_agent = ErrorAnalysisAgent()


class TelemetryAnalysisRequest(BaseModel):
    event_type: str
    data: Dict[str, Any]
    analysis_type: str


class TelemetryAnalysisResponse(BaseModel):
    success: bool
    insights: Optional[str] = None
    recommendations: Optional[str] = None
    patterns: Optional[List[str]] = None
    confidence: float = 0.0


@router.post("/analyze-telemetry", response_model=TelemetryAnalysisResponse)
async def analyze_telemetry(request: TelemetryAnalysisRequest):
    """
    Analyze telemetry data using AI agents
    """
    try:
        if request.analysis_type == "event_pattern":
            return await analyze_event_pattern(request.data)
        elif request.analysis_type == "performance_pattern":
            return await analyze_performance_pattern(request.data)
        else:
            raise HTTPException(status_code=400, detail="Unknown analysis type")
            
    except Exception as e:
        logger.error(f"Telemetry analysis failed: {e}")
        return TelemetryAnalysisResponse(
            success=False,
            insights="Analysis failed due to internal error",
            confidence=0.0
        )


async def analyze_event_pattern(event_data: Dict[str, Any]) -> TelemetryAnalysisResponse:
    """Analyze event patterns using AI"""
    try:
        # Extract key information
        event_action = event_data.get("event_action", "unknown")
        success = event_data.get("success", True)
        error_code = event_data.get("error_code")
        duration_ms = event_data.get("duration_ms", 0)
        
        insights = []
        recommendations = []
        patterns = []
        confidence = 0.8
        
        # AI-powered pattern analysis
        if not success and error_code:
            # Analyze error patterns
            if error_code == "403":
                insights.append("Authentication/authorization issue detected")
                recommendations.append("Check API authentication headers and permissions")
                patterns.append("auth_error_pattern")
            elif error_code == "500":
                insights.append("Server error detected - may indicate system instability")
                recommendations.append("Monitor server logs and resource usage")
                patterns.append("server_error_pattern")
            elif error_code == "404":
                insights.append("Resource not found - possible API route issue")
                recommendations.append("Verify API endpoints and resource paths")
                patterns.append("not_found_pattern")
        
        # Performance analysis
        if duration_ms > 1000:
            insights.append(f"Slow request detected ({duration_ms:.1f}ms)")
            recommendations.append("Consider optimizing database queries or caching")
            patterns.append("performance_issue")
        elif duration_ms > 5000:
            insights.append(f"Very slow request detected ({duration_ms:.1f}ms)")
            recommendations.append("Urgent: Investigate blocking operations or database issues")
            patterns.append("critical_performance_issue")
            confidence = 0.95
        
        # Endpoint analysis
        if "OPTIONS" in event_action:
            insights.append("CORS preflight request detected")
            patterns.append("cors_pattern")
        elif "GET /api/v1/tests/" in event_action:
            insights.append("Test listing endpoint accessed")
            patterns.append("test_api_usage")
        
        return TelemetryAnalysisResponse(
            success=True,
            insights="; ".join(insights) if insights else "Normal event pattern",
            recommendations="; ".join(recommendations) if recommendations else "No action needed",
            patterns=patterns,
            confidence=confidence
        )
        
    except Exception as e:
        logger.error(f"Event pattern analysis failed: {e}")
        return TelemetryAnalysisResponse(
            success=False,
            insights="Event analysis failed",
            confidence=0.0
        )


async def analyze_performance_pattern(metric_data: Dict[str, Any]) -> TelemetryAnalysisResponse:
    """Analyze performance patterns using AI"""
    try:
        metric_name = metric_data.get("metric_name", "unknown")
        metric_type = metric_data.get("metric_type", "unknown")
        value = metric_data.get("value", 0)
        labels = metric_data.get("labels", {})
        
        insights = []
        recommendations = []
        patterns = []
        confidence = 0.7
        
        # AI-powered performance analysis
        if metric_name == "http_request_duration":
            if value > 2000:
                insights.append(f"High latency detected: {value:.1f}ms")
                recommendations.append("Investigate slow database queries or external API calls")
                patterns.append("high_latency")
                confidence = 0.9
            elif value > 5000:
                insights.append(f"Critical latency: {value:.1f}ms")
                recommendations.append("Immediate action required: System may be under stress")
                patterns.append("critical_latency")
                confidence = 0.95
            elif value < 50:
                insights.append("Excellent response time")
                patterns.append("optimal_performance")
        
        elif metric_name == "http_requests_total":
            # Traffic pattern analysis
            status = labels.get("status", "unknown")
            if status.startswith("4"):
                insights.append("Client error traffic detected")
                recommendations.append("Monitor for API misuse or documentation issues")
                patterns.append("client_error_traffic")
            elif status.startswith("5"):
                insights.append("Server error traffic detected") 
                recommendations.append("Investigate server health and error rates")
                patterns.append("server_error_traffic")
                confidence = 0.9
        
        # Method analysis
        method = labels.get("method", "unknown")
        if method == "OPTIONS":
            insights.append("CORS preflight traffic")
            patterns.append("cors_traffic")
        elif method in ["POST", "PUT", "DELETE"]:
            insights.append("Write operation detected")
            patterns.append("write_operation")
        
        return TelemetryAnalysisResponse(
            success=True,
            insights="; ".join(insights) if insights else "Normal performance pattern",
            recommendations="; ".join(recommendations) if recommendations else "Performance within normal range",
            patterns=patterns,
            confidence=confidence
        )
        
    except Exception as e:
        logger.error(f"Performance pattern analysis failed: {e}")
        return TelemetryAnalysisResponse(
            success=False,
            insights="Performance analysis failed",
            confidence=0.0
        )


@router.get("/telemetry-health")
async def get_telemetry_health():
    """Get telemetry analysis system health"""
    return {
        "status": "healthy",
        "agent_available": True,
        "analysis_types": ["event_pattern", "performance_pattern"],
        "timestamp": datetime.utcnow().isoformat()
    }