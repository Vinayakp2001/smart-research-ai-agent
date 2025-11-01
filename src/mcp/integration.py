"""Integration helper for MCP with existing agent framework."""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable

from .manager import MCPServerManager
from .executor import MCPExecutor
from .models import MCPToolResult

logger = logging.getLogger(__name__)


class MCPIntegration:
    """High-level integration class for MCP functionality."""
    
    def __init__(self, config_path: str = ".kiro/settings/mcp.json", 
                 builtin_executor: Optional[Callable] = None):
        self.manager = MCPServerManager(config_path)
        self.executor = MCPExecutor(self.manager, builtin_executor)
        self._initialized = False
    
    async def initialize(self) -> bool:
        """Initialize the MCP integration."""
        try:
            await self.manager.initialize()
            self._initialized = True
            logger.info("MCP integration initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize MCP integration: {e}")
            return False
    
    def register_builtin_tools(self, tools: List[Dict[str, Any]]) -> None:
        """Register built-in tools for fallback."""
        if not self._initialized:
            logger.warning("MCP integration not initialized, registering tools anyway")
        
        self.manager.register_builtin_tools(tools)
    
    def get_tools_for_llm(self) -> List[Dict[str, Any]]:
        """Get all available tools in OpenAI format for LLM."""
        if not self._initialized:
            logger.warning("MCP integration not initialized, returning empty tool list")
            return []
        
        return self.manager.get_all_tools_for_llm()
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute a tool through MCP or built-in fallback."""
        if not self._initialized:
            return MCPToolResult(
                success=False,
                error="MCP integration not initialized",
                tool_name=tool_name
            )
        
        return await self.executor.execute_tool(tool_name, parameters)
    
    def get_server_status(self) -> Dict[str, Any]:
        """Get status of all MCP servers."""
        if not self._initialized:
            return {}
        
        return self.manager.get_all_server_status()
    
    def get_tool_registry_stats(self) -> Dict[str, Any]:
        """Get tool registry statistics."""
        if not self._initialized:
            return {}
        
        return self.manager.tool_registry.get_statistics()
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        return self.executor.get_execution_stats()
    
    async def shutdown(self) -> None:
        """Shutdown the MCP integration."""
        if self._initialized:
            await self.manager.shutdown()
            self._initialized = False
            logger.info("MCP integration shutdown complete")
    
    def is_initialized(self) -> bool:
        """Check if MCP integration is initialized."""
        return self._initialized
    
    def list_available_tools(self) -> List[Dict[str, Any]]:
        """List all available tools with their information."""
        if not self._initialized:
            return []
        
        return self.manager.tool_registry.list_tools()
    
    def search_tools(self, query: str) -> List[Dict[str, Any]]:
        """Search for tools by name or description."""
        if not self._initialized:
            return []
        
        return self.manager.tool_registry.search_tools(query)