"""LLM provider factory for creating LLM instances."""

from typing import Optional
from .base import BaseLLM
from .openai_provider import OpenAIProvider
from .google_provider import GoogleProvider
from .ollama_provider import OllamaProvider
from .mock_provider import MockProvider
from ..config import get_config_manager

class LLMFactory:
    """Factory class for creating LLM provider instances."""
    
    @staticmethod
    def create_llm(provider: str = None, api_key: str = None, model: str = None) -> BaseLLM:
        """Create an LLM instance based on the provider."""
        
        config_manager = get_config_manager()
        agent_config = config_manager.get_configuration()
        
        if provider is None:
            provider = agent_config.default_provider
        
        if api_key is None:
            # Try to get API key from environment
            import os
            if provider == "openai":
                api_key = os.getenv("OPENAI_API_KEY")
            elif provider == "google":
                api_key = os.getenv("GOOGLE_API_KEY")
            
            if provider not in ["ollama", "mock"] and not api_key:
                print(f"Warning: No API key found for provider: {provider}, using mock provider")
                provider = "mock"
        
        if provider == "openai":
            model = model or "gpt-3.5-turbo"
            return OpenAIProvider(api_key, model)
        
        elif provider == "google":
            model = model or "gemini-pro"
            return GoogleProvider(api_key, model)

        elif provider == "ollama":
            model = model or "llama2"
            return OllamaProvider(model=model, host="http://localhost:11434")

        elif provider == "mock":
            model = model or "mock-model"
            return MockProvider(api_key="", model=model)

        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
    
    @staticmethod
    def get_available_providers() -> list:
        """Get list of available LLM providers."""
        import os
        providers = []
        
        if os.getenv("OPENAI_API_KEY"):
            providers.append("openai")
        if os.getenv("GOOGLE_API_KEY"):
            providers.append("google")
        providers.append("ollama")
        providers.append("mock")
        
        return providers
