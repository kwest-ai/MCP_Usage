"""
RunManifest schema for test execution configuration.
Defines browser configurations and execution environment.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class BrowserConf(BaseModel):
    """Browser configuration for test execution."""
    family: str = Field(
        description="Browser family (chromium, firefox, webkit)"
    )
    version: Optional[str] = Field(
        default=None,
        description="Specific browser version (optional)"
    )
    viewport: str = Field(
        default="1280x800",
        description="Browser viewport size"
    )
    locale: str = Field(
        default="en-US",
        description="Browser locale"
    )

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "family": "chromium",
                    "version": "118.0.5993.70",
                    "viewport": "1280x800",
                    "locale": "en-US"
                },
                {
                    "family": "firefox",
                    "viewport": "1920x1080",
                    "locale": "en-GB"
                }
            ]
        }


class RunManifest(BaseModel):
    """Complete run configuration manifest."""
    schema: str = Field(
        default="run_manifest@1",
        description="Schema version for compatibility"
    )
    plan_id: str = Field(
        description="ID of the test plan to execute"
    )
    run_id: str = Field(
        description="Unique ID for this run"
    )
    env: Dict[str, str] = Field(
        description="Environment variables for test execution"
    )
    browser_matrix: List[BrowserConf] = Field(
        description="List of browser configurations to test against"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "schema": "run_manifest@1",
                "plan_id": "01H8EXAMPLE123",
                "run_id": "01H8RUNEXAMPLE456",
                "env": {
                    "BASE_URL": "https://app.example.com",
                    "EMAIL": "test@example.com",
                    "PASSWORD": "secure123"
                },
                "browser_matrix": [
                    {
                        "family": "chromium",
                        "viewport": "1280x800",
                        "locale": "en-US"
                    },
                    {
                        "family": "firefox",
                        "viewport": "1280x800",
                        "locale": "en-US"
                    }
                ]
            }
        }