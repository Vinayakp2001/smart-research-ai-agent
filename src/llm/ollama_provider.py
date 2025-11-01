"""Ollama local LLM provider (free, runs models locally)."""

import json
from typing import List, Dict, Any, Optional
import requests

from .base import BaseLLM, LLMResponse, Message, ToolCall


class OllamaProvider(BaseLLM):
    """Uses the Ollama HTTP API (default host: http://127.0.0.1:11434)."""

    def __init__(self, api_key: str = "", model: str = "llama3.1:8b", host: str = "http://127.0.0.1:11434"):
        super().__init__(api_key, model)
        self.host = host.rstrip('/')

    def generate_response(
        self,
        messages: List[Message],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1
    ) -> LLMResponse:
        # Convert to a single prompt with simple chat formatting
        prompt_parts: List[str] = []
        for m in messages:
            if m.role == "system":
                prompt_parts.append(f"[system]\n{m.content}\n")
            elif m.role == "user":
                prompt_parts.append(f"[user]\n{m.content}\n")
            elif m.role == "assistant":
                prompt_parts.append(f"[assistant]\n{m.content}\n")
            elif m.role == "tool":
                prompt_parts.append(f"[tool]\n{m.content}\n")
        prompt = "\n".join(prompt_parts)

        payload = {
            "model": self.model,
            "prompt": prompt,
            "options": {
                "temperature": temperature
            },
            "stream": False
        }
        try:
            resp = requests.post(f"{self.host}/api/generate", json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("response", "")
            # Ollama doesn't support structured tool calls the same way; return none
            return LLMResponse(
                content=content,
                tool_calls=[],
                finish_reason="stop",
                usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            )
        except Exception as e:
            raise Exception(f"Ollama API error: {str(e)}")


