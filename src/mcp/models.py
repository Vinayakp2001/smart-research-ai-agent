"""Data models for MCP integration."""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from enum import Enum
from datetime import datetime


class MCPServerStatus(Enum):
    """Status of an MCP server."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    DISABLED = "disabled"


@dataclass
class MCPTool:
    """Represents a tool available from an MCP server."""
    name: str
    description: str
    parameters: Dict[str, Any]
    server_name: str
    auto_approved: bool = False
    
    def to_openai_format(self) -> Dict[str, Any]:
        """Convert to OpenAI function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


@dataclass
class MCPServer:
    """Represents an MCP server configuration and state."""
    name: str
    command: str
    args: List[str]
    env: Dict[str, str] = field(default_factory=dict)
    disabled: bool = False
    auto_approve: List[str] = field(default_factory=list)
    
    # Runtime state
    status: MCPServerStatus = MCPServerStatus.DISCONNECTED
    tools: List[MCPTool] = field(default_factory=list)
    last_error: Optional[str] = None
    last_connected: Optional[datetime] = None
    connection_attempts: int = 0
    process: Optional[Any] = None  # Will hold the actual process object
    
    def is_available(self) -> bool:
        """Check if server is available for tool execution."""
        return self.status == MCPServerStatus.CONNECTED and not self.disabled
    
    def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """Get a specific tool by name."""
        for tool in self.tools:
            if tool.name == tool_name:
                return tool
        return None
    
    def is_tool_auto_approved(self, tool_name: str) -> bool:
        """Check if a tool is auto-approved for execution."""
        return tool_name in self.auto_approve


@dataclass
class MCPToolResult:
    """Result of executing an MCP tool."""
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    server_name: str = ""
    tool_name: str = ""