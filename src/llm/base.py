"""Base LLM interface for the agent."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class ToolCall:
    """Represents a function/tool call from the LLM."""
    name: str
    arguments: Dict[str, Any]
    id: Optional[str] = None

@dataclass
class LLMResponse:
    """Represents a response from the LLM."""
    content: str
    tool_calls: List[ToolCall]
    finish_reason: str
    usage: Dict[str, int]

@dataclass
class Message:
    """Represents a message in the conversation."""
    role: str  # "system", "user", "assistant", "tool"
    content: str
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None

class BaseLLM(ABC):
    """Abstract base class for LLM providers."""
    
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        self.conversation_history: List[Message] = []
    
    @abstractmethod
    def generate_response(
        self, 
        messages: List[Message], 
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass
    
    def add_message(self, message: Message):
        """Add a message to the conversation history."""
        self.conversation_history.append(message)
    
    def clear_history(self):
        """Clear the conversation history."""
        self.conversation_history.clear()
    
    def get_history(self) -> List[Message]:
        """Get the conversation history."""
        return self.conversation_history.copy()


