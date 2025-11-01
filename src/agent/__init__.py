"""Agent package with core and enhanced agent implementations."""

try:
    from .core import LLMAgent, AgentResponse
    from .enhanced import EnhancedLLMAgent, EnhancedAgentResponse
    from .tools_interface import UnifiedToolInterface, ToolInfo
    # Import compatibility functions separately to avoid circular imports
    ENHANCED_FEATURES_AVAILABLE = True
except ImportError as e:
    # Fallback for import issues
    LLMAgent = None
    AgentResponse = None
    EnhancedLLMAgent = None
    EnhancedAgentResponse = None
    UnifiedToolInterface = None
    ToolInfo = None
    ENHANCED_FEATURES_AVAILABLE = False

__all__ = [
    "LLMAgent", 
    "AgentResponse", 
    "EnhancedLLMAgent", 
    "EnhancedAgentResponse",
    "UnifiedToolInterface",
    "ToolInfo",
    "ENHANCED_FEATURES_AVAILABLE"
]


