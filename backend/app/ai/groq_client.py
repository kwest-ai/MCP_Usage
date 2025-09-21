"""
Groq LLM client configuration and utilities.
"""

import os
from typing import Optional, Dict, Any
import httpx
import asyncio
from dataclasses import dataclass
from app.telemetry.logging import get_logger

logger = get_logger(__name__)


@dataclass
class GroqResponse:
    """Response from Groq API."""
    content: str
    model: str
    usage: Dict[str, Any]
    finish_reason: str


class GroqClient:
    """Async client for Groq API interactions."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "llama-3.1-8b-instant"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("Groq API key is required. Set GROQ_API_KEY environment variable.")
        
        self.model = model
        self.base_url = "https://api.groq.com/openai/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def complete(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.1,
        timeout: int = 30
    ) -> GroqResponse:
        """
        Generate a completion using Groq API.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt for behavior guidance
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0 to 1.0)
            timeout: Request timeout in seconds
            
        Returns:
            GroqResponse with the completion
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }
        
        logger.info("Sending request to Groq API", model=self.model, prompt_length=len(prompt))
        
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
                
                choice = data["choices"][0]
                return GroqResponse(
                    content=choice["message"]["content"],
                    model=data["model"],
                    usage=data.get("usage", {}),
                    finish_reason=choice.get("finish_reason", "unknown")
                )
                
        except httpx.HTTPStatusError as e:
            logger.error("Groq API HTTP error", status_code=e.response.status_code, response=e.response.text)
            raise Exception(f"Groq API error: {e.response.status_code} - {e.response.text}")
        except httpx.TimeoutException:
            logger.error("Groq API timeout", timeout=timeout)
            raise Exception(f"Groq API request timed out after {timeout} seconds")
        except Exception as e:
            logger.error("Groq API unexpected error", error=str(e))
            raise Exception(f"Groq API request failed: {str(e)}")


# Global client instance
_groq_client: Optional[GroqClient] = None


def get_groq_client() -> GroqClient:
    """Get or create the global Groq client instance."""
    global _groq_client
    if _groq_client is None:
        _groq_client = GroqClient()
    return _groq_client


async def quick_completion(prompt: str, system_prompt: Optional[str] = None) -> str:
    """
    Quick helper for simple completions.
    
    Args:
        prompt: User prompt
        system_prompt: Optional system prompt
        
    Returns:
        Generated text content
    """
    client = get_groq_client()
    response = await client.complete(prompt, system_prompt)
    return response.content