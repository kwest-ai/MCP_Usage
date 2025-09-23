import os
import httpx
from typing import List, Dict, Any, Optional
from app.core.config import settings


class GroqClient:
    """Thin Groq Chat Completions client over HTTP to avoid extra deps."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, timeout: float = 30.0):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.model = model or settings.GROQ_MODEL
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.client = httpx.AsyncClient(timeout=timeout)

    async def chat(self, messages: List[Dict[str, str]], temperature: float = 0.2, max_tokens: Optional[int] = None) -> str:
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        # Use passed max_tokens or default to 1024
        tokens = max_tokens if max_tokens is not None else 1024

        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_tokens": tokens,
            "messages": messages,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        try:
            resp = await self.client.post(self.base_url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Rate limit error - include Groq API info for frontend detection
                error_details = e.response.text if hasattr(e.response, 'text') else str(e)
                raise httpx.HTTPStatusError(
                    f"Rate limit exceeded from api.groq.com: {error_details}",
                    request=e.request,
                    response=e.response
                )
            else:
                raise

    async def aclose(self):
        await self.client.aclose()
