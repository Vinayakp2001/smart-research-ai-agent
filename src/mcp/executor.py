"""MCP tool execution framework."""

import asyncio
import logging
from typing import Dict, Any, Optional, Union
from datetime import datetime

from .models import MCPToolResult, MCPTool
from .manager import MCPServerManager
from .registry import ToolRegistry

logger = logging.getLogger(__name__)


class MCPExecutor:
    """Handles execution of MCP tools with fallback to built-in tools."""
    
    def __init__(self, mcp_manager: MCPServerManager, builtin_executor: Optional[callable] = None):
        self.mcp_manager = mcp_manager
        self.builtin_executor = builtin_executor
        self.execution_history: list = []
        
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any], 
                          allow_fallback: bool = True) -> MCPToolResult:
        """Execute a tool, with optional fallback to built-in implementation."""
        
        # Log the execution attempt
        execution_record = {
            "tool_name": tool_name,
            "parameters": parameters,
            "timestamp": datetime.now(),
            "attempt_type": None,
            "success": False,
            "result": None,
            "error": None
        }
        
        try:
            # First, try to validate the tool call
            if not self.mcp_manager.validate_tool_call(tool_name, parameters):
                execution_record["attempt_type"] = "validation_failed"
                execution_record["error"] = "Tool validation failed"
                self.execution_history.append(execution_record)
                
                return MCPToolResult(
                    success=False,
                    error="Tool validation failed",
                    tool_name=tool_name
                )
            
            # Check if it's an MCP tool
            if self.mcp_manager.tool_registry.is_mcp_tool(tool_name):
                execution_record["attempt_type"] = "mcp"
                result = await self.mcp_manager.execute_tool(tool_name, parameters)
                
                execution_record["success"] = result.success
                execution_record["result"] = result.result
                execution_record["error"] = result.error
                self.execution_history.append(execution_record)
                
                # If MCP execution failed and fallback is allowed, try built-in
                if not result.success and allow_fallback and self._has_builtin_fallback(tool_name):
                    logger.info(f"MCP execution failed for {tool_name}, trying built-in fallback")
                    return await self._execute_builtin_fallback(tool_name, parameters)
                
                return result
            
            # If not an MCP tool, try built-in execution
            elif self.mcp_manager.tool_registry.is_builtin_tool(tool_name):
                execution_record["attempt_type"] = "builtin"
                result = await self._execute_builtin_tool(tool_name, parameters)
                
                execution_record["success"] = result.success
                execution_record["result"] = result.result
                execution_record["error"] = result.error
                self.execution_history.append(execution_record)
                
                return result
            
            else:
                # Tool not found
                execution_record["attempt_type"] = "not_found"
                execution_record["error"] = f"Tool not found: {tool_name}"
                self.execution_history.append(execution_record)
                
                return MCPToolResult(
                    success=False,
                    error=f"Tool not found: {tool_name}",
                    tool_name=tool_name
                )
                
        except Exception as e:
            execution_record["error"] = str(e)
            self.execution_history.append(execution_record)
            
            logger.error(f"Unexpected error executing tool {tool_name}: {e}")
            return MCPToolResult(
                success=False,
                error=f"Execution error: {str(e)}",
                tool_name=tool_name
            )
    
    async def _execute_builtin_tool(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute a built-in tool."""
        if not self.builtin_executor:
            return MCPToolResult(
                success=False,
                error="No built-in executor configured",
                tool_name=tool_name
            )
        
        try:
            # Call the built-in executor (this would be the existing tool execution logic)
            result = await self._call_builtin_executor(tool_name, parameters)
            
            return MCPToolResult(
                success=True,
                result=result,
                tool_name=tool_name
            )
            
        except Exception as e:
            return MCPToolResult(
                success=False,
                error=str(e),
                tool_name=tool_name
            )
    
    async def _execute_builtin_fallback(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute built-in fallback when MCP tool fails."""
        logger.info(f"Executing built-in fallback for {tool_name}")
        return await self._execute_builtin_tool(tool_name, parameters)
    
    async def _call_builtin_executor(self, tool_name: str, parameters: Dict[str, Any]) -> Any:
        """Call the built-in executor function."""
        if asyncio.iscoroutinefunction(self.builtin_executor):
            return await self.builtin_executor(tool_name, parameters)
        else:
            return self.builtin_executor(tool_name, parameters)
    
    def _has_builtin_fallback(self, tool_name: str) -> bool:
        """Check if a built-in fallback exists for the tool."""
        return (self.builtin_executor is not None and 
                self.mcp_manager.tool_registry.is_builtin_tool(tool_name))
    
    def get_execution_history(self) -> list:
        """Get the execution history."""
        return self.execution_history.copy()
    
    def clear_execution_history(self) -> None:
        """Clear the execution history."""
        self.execution_history.clear()
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        if not self.execution_history:
            return {
                "total_executions": 0,
                "successful_executions": 0,
                "failed_executions": 0,
                "mcp_executions": 0,
                "builtin_executions": 0,
                "success_rate": 0.0
            }
        
        total = len(self.execution_history)
        successful = sum(1 for record in self.execution_history if record["success"])
        mcp_executions = sum(1 for record in self.execution_history if record["attempt_type"] == "mcp")
        builtin_executions = sum(1 for record in self.execution_history if record["attempt_type"] == "builtin")
        
        return {
            "total_executions": total,
            "successful_executions": successful,
            "failed_executions": total - successful,
            "mcp_executions": mcp_executions,
            "builtin_executions": builtin_executions,
            "success_rate": successful / total if total > 0 else 0.0
        }