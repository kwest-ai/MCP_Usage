"""
CompiledPlan schema for MCP (Model Context Protocol) test execution.
Defines the structure for test plans with step-by-step instructions.
"""

from pydantic import BaseModel, Field
from typing import List, Literal, Dict, Any, Optional


class MCPToolCall(BaseModel):
    """Single MCP tool call with arguments."""
    tool: Literal[
        "navigate", "fillByRole", "clickByRole", "expectByRole",
        "expectURL", "snapshotARIA", "waitForSelector", "screenshot",
        "getText", "getAttribute", "wait", "browser_action"
    ] = Field(description="MCP tool name to execute")
    args: Dict[str, Any] = Field(description="Arguments for the tool call")

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "tool": "navigate",
                    "args": {"url": "{{BASE_URL}}/login"}
                },
                {
                    "tool": "fillByRole",
                    "args": {
                        "role": "textbox",
                        "name": "Email",
                        "value": "{{EMAIL}}"
                    }
                },
                {
                    "tool": "clickByRole",
                    "args": {
                        "role": "button",
                        "name": "Log in"
                    }
                },
                {
                    "tool": "expectByRole",
                    "args": {
                        "role": "heading",
                        "name": "Welcome"
                    }
                }
            ]
        }


class CompiledPlan(BaseModel):
    """Complete test plan with MCP steps and metadata."""
    schema: Literal["compiled_plan@1"] = Field(
        default="compiled_plan@1",
        description="Schema version for compatibility"
    )
    steps: List[MCPToolCall] = Field(
        description="Ordered list of test steps to execute"
    )
    assertions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Additional assertions to validate"
    )
    meta: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata about the test plan"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "schema": "compiled_plan@1",
                "steps": [
                    {
                        "tool": "navigate",
                        "args": {"url": "{{BASE_URL}}/login"}
                    },
                    {
                        "tool": "fillByRole",
                        "args": {
                            "role": "textbox",
                            "name": "Email",
                            "value": "{{EMAIL}}"
                        }
                    },
                    {
                        "tool": "fillByRole",
                        "args": {
                            "role": "textbox",
                            "name": "Password",
                            "value": "{{PASSWORD}}"
                        }
                    },
                    {
                        "tool": "clickByRole",
                        "args": {
                            "role": "button",
                            "name": "Log in"
                        }
                    },
                    {
                        "tool": "expectByRole",
                        "args": {
                            "role": "heading",
                            "name": "Welcome"
                        }
                    },
                    {
                        "tool": "snapshotARIA",
                        "args": {"label": "post_login"}
                    }
                ],
                "assertions": [],
                "meta": {
                    "author": "qa-team",
                    "description": "Basic login flow test"
                }
            }
        }