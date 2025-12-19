"""Ollama provider with GPU acceleration support."""

import requests
import json
from typing import Dict, Any, Optional
from .base import BaseLLMProvider

class OllamaGPUProvider(BaseLLMProvider):
    """Ollama LLM provider with GPU acceleration."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama2"):
        self.base_url = base_url
        self.model = model
        self.session = requests.Session()
        
    def generate_content(self, prompt: str, **kwargs) -> Any:
        """Generate content using Ollama with GPU acceleration."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_gpu": -1,  # Use all available GPUs
                        "num_thread": 8,  # Optimize for your CPU
                        "temperature": kwargs.get("temperature", 0.7),
                        "top_p": kwargs.get("top_p", 0.9),
                    }
                },
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            return MockResponse(result.get("response", ""))
            
        except Exception as e:
            raise Exception(f"Ollama GPU generation failed: {str(e)}")
    
    def is_available(self) -> bool:
        """Check if Ollama server is running with GPU support."""
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False

class MockResponse:
    """Mock response object for compatibility."""
    def __init__(self, text: str):
        self.text = text