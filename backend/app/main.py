"""
QA Test Execution Service - Main FastAPI Application
Phase 1: Deterministic, auditable test execution service
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.utils.config import get_settings
from app.telemetry.logging import setup_logging
from app.core.db import init_db
from app.core.ai_telemetry import ai_telemetry_middleware, initialize_ai_telemetry
from app.api.tests import router as tests_router
from app.api.runs import router as runs_router
from app.api.events import router as events_router
from app.api.vnc import router as vnc_router
from app.api.artifacts import router as artifacts_router
from app.api.telemetry import router as telemetry_router
from app.api.sessions import router as sessions_router
from app.api.mcp_sessions import router as mcp_sessions_router
from app.api.dashboard import router as dashboard_router
from app.api.projects import router as projects_router
from app.api.debug import debug_router
from app.api.echo import echo_router
from app.api.ai_test import router as ai_test_router

# Initialize logging
setup_logging()

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="QA Test Execution Service",
        description="Deterministic, auditable test execution with Playwright",
        version="1.0.0",
        docs_url="/docs" if settings.app_env == "dev" else None,
        redoc_url="/redoc" if settings.app_env == "dev" else None,
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    
    # Add AI-powered telemetry middleware
    @app.middleware("http")
    async def ai_telemetry_middleware_wrapper(request: Request, call_next):
        try:
            return await ai_telemetry_middleware(request, call_next)
        except Exception as e:
            print(f"AI Telemetry middleware error: {e}")
            # Return the response without telemetry if middleware fails
            return await call_next(request)
    
    # Initialize database and AI telemetry
    @app.on_event("startup")
    async def startup_event():
        init_db()
        await initialize_ai_telemetry()
    
    # Include API routers
    app.include_router(tests_router, prefix="/api/v1")
    app.include_router(runs_router, prefix="/api/v1")
    app.include_router(events_router, prefix="/api/v1")
    app.include_router(vnc_router, prefix="/api/v1")
    app.include_router(artifacts_router, prefix="/api/v1")
    app.include_router(telemetry_router, prefix="/api/v1")
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(projects_router, prefix="/api/v1")
    app.include_router(sessions_router)
    app.include_router(mcp_sessions_router)
    app.include_router(debug_router)
    app.include_router(echo_router)
    app.include_router(ai_test_router, prefix="/api/v1")
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "qa-test-execution",
            "version": "1.0.0"
        }
    
    # AI Telemetry health endpoint
    @app.get("/telemetry-status")
    async def telemetry_status():
        """Get AI telemetry system status."""
        from app.core.ai_telemetry import get_telemetry_health
        return await get_telemetry_health()
    
    # Error handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "type": "internal_error"}
        )
    
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.app_env == "dev"
    )