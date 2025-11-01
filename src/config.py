"""Configuration management for the LLM Agent."""

import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
try:
    load_dotenv()
except Exception as e:
    print(f"Warning: Could not load .env file: {e}")
    print("Using environment variables only.")

class Config:
    """Configuration class for the LLM Agent."""
    
    # LLM Provider Settings
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")
    ANTHROPIC_API_KEY: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    
    # Search API Settings
    GOOGLE_SEARCH_API_KEY: Optional[str] = os.getenv("GOOGLE_SEARCH_API_KEY")
    GOOGLE_SEARCH_ENGINE_ID: Optional[str] = os.getenv("GOOGLE_SEARCH_ENGINE_ID")
    SERPER_API_KEY: Optional[str] = os.getenv("SERPER_API_KEY")
    BING_SEARCH_API_KEY: Optional[str] = os.getenv("BING_SEARCH_API_KEY")
    
    # Default LLM Provider (can be changed)
    DEFAULT_LLM_PROVIDER: str = os.getenv("DEFAULT_LLM_PROVIDER", "mock")  # options: "mock", "ollama", "openai", "google", "anthropic"
    
    # Model Settings
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    GOOGLE_MODEL: str = "gemini-2.0-flash"
    ANTHROPIC_MODEL: str = "claude-3-sonnet-20240229"
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    
    # Agent Settings
    MAX_ITERATIONS: int = 10
    MAX_TOOL_CALLS_PER_ITERATION: int = 5
    
    @classmethod
    def get_llm_api_key(cls, provider: str = None) -> Optional[str]:
        """Get API key for the specified LLM provider."""
        if provider is None:
            provider = cls.DEFAULT_LLM_PROVIDER
            
        if provider == "openai":
            return cls.OPENAI_API_KEY
        elif provider == "google":
            return cls.GOOGLE_API_KEY
        elif provider == "anthropic":
            return cls.ANTHROPIC_API_KEY
        elif provider == "ollama":
            return ""  # no API key required
        elif provider == "mock":
            return ""  # no API key required
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that required configuration is present."""
        # Allow running with Ollama or Mock (no API key)
        if cls.DEFAULT_LLM_PROVIDER in ["ollama", "mock"]:
            return True
        else:
            # Check if at least one LLM provider is configured
            llm_keys = [cls.OPENAI_API_KEY, cls.GOOGLE_API_KEY, cls.ANTHROPIC_API_KEY]
            if not any(llm_keys):
                print("Warning: No LLM API keys found. Please set up at least one LLM provider or set DEFAULT_LLM_PROVIDER=mock.")
                return False
            
        # Check if at least one search API is configured
        search_keys = [cls.GOOGLE_SEARCH_API_KEY, cls.SERPER_API_KEY, cls.BING_SEARCH_API_KEY]
        if not any(search_keys):
            print("Warning: No search API keys found. Search functionality will be limited.")
            
        return True
