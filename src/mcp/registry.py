"""Tool registry for managing MCP and built-in tools."""

import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass

from .models import MCPTool, MCPToolResult

logger = logging.getLogger(__name__)


@dataclass
class ToolValidationResult:
    """Result of tool parameter validation."""
    valid: bool
    errors: List[str]
    sanitized_params: Optional[Dict[str, Any]] = None


class ToolRegistry:
    """Registry for managing both MCP and built-in tools."""
    
    def __init__(self):
        self.mcp_tools: Dict[str, MCPTool] = {}
        self.builtin_tools: Dict[str, Dict[str, Any]] = {}
        self._tool_validators: Dict[str, callable] = {}
        
    def register_mcp_tool(self, tool: MCPTool) -> None:
        """Register an MCP tool in the registry."""
        if tool.name in self.mcp_tools:
            logger.warning(f"Overwriting existing MCP tool: {tool.name}")
        
        self.mcp_tools[tool.name] = tool
        logger.debug(f"Registered MCP tool: {tool.name} from server {tool.server_name}")
    
    def register_builtin_tool(self, tool_definition: Dict[str, Any]) -> None:
        """Register a built-in tool in the registry."""
        tool_name = tool_definition.get("function", {}).get("name")
        if not tool_name:
            raise ValueError("Tool definition must include function.name")
        
        if tool_name in self.builtin_tools:
            logger.warning(f"Overwriting existing built-in tool: {tool_name}")
        
        self.builtin_tools[tool_name] = tool_definition
        logger.debug(f"Registered built-in tool: {tool_name}")
    
    def unregister_mcp_tool(self, tool_name: str) -> bool:
        """Unregister an MCP tool."""
        if tool_name in self.mcp_tools:
            del self.mcp_tools[tool_name]
            logger.debug(f"Unregistered MCP tool: {tool_name}")
            return True
        return False
    
    def unregister_server_tools(self, server_name: str) -> int:
        """Unregister all tools from a specific server."""
        tools_to_remove = [
            name for name, tool in self.mcp_tools.items() 
            if tool.server_name == server_name
        ]
        
        for tool_name in tools_to_remove:
            del self.mcp_tools[tool_name]
        
        logger.debug(f"Unregistered {len(tools_to_remove)} tools from server {server_name}")
        return len(tools_to_remove)
    
    def get_tool(self, tool_name: str) -> Optional[Union[MCPTool, Dict[str, Any]]]:
        """Get a tool by name (MCP tools take precedence over built-in)."""
        if tool_name in self.mcp_tools:
            return self.mcp_tools[tool_name]
        elif tool_name in self.builtin_tools:
            return self.builtin_tools[tool_name]
        return None
    
    def get_all_tools(self) -> Dict[str, Union[MCPTool, Dict[str, Any]]]:
        """Get all registered tools (MCP and built-in)."""
        all_tools = {}
        all_tools.update(self.builtin_tools)
        all_tools.update(self.mcp_tools)  # MCP tools override built-in
        return all_tools
    
    def get_mcp_tools(self) -> Dict[str, MCPTool]:
        """Get only MCP tools."""
        return self.mcp_tools.copy()
    
    def get_builtin_tools(self) -> Dict[str, Dict[str, Any]]:
        """Get only built-in tools."""
        return self.builtin_tools.copy()
    
    def get_tools_for_llm(self) -> List[Dict[str, Any]]:
        """Get all tools in OpenAI function calling format for LLM."""
        tools = []
        
        # Add built-in tools first
        for tool_def in self.builtin_tools.values():
            tools.append(tool_def)
        
        # Add MCP tools (will override built-in if same name)
        for mcp_tool in self.mcp_tools.values():
            # Remove any built-in tool with the same name
            tools = [t for t in tools if t.get("function", {}).get("name") != mcp_tool.name]
            # Add the MCP tool
            tools.append(mcp_tool.to_openai_format())
        
        return tools
    
    def is_mcp_tool(self, tool_name: str) -> bool:
        """Check if a tool is an MCP tool."""
        return tool_name in self.mcp_tools
    
    def is_builtin_tool(self, tool_name: str) -> bool:
        """Check if a tool is a built-in tool."""
        return tool_name in self.builtin_tools
    
    def validate_tool_parameters(self, tool_name: str, parameters: Dict[str, Any]) -> ToolValidationResult:
        """Validate parameters for a tool."""
        tool = self.get_tool(tool_name)
        if not tool:
            return ToolValidationResult(
                valid=False,
                errors=[f"Tool not found: {tool_name}"]
            )
        
        # Get parameter schema
        if isinstance(tool, MCPTool):
            param_schema = tool.parameters
        else:
            param_schema = tool.get("function", {}).get("parameters", {})
        
        # Perform validation
        errors = []
        sanitized_params = {}
        
        # Check required parameters
        required_params = param_schema.get("required", [])
        for param in required_params:
            if param not in parameters:
                errors.append(f"Missing required parameter: {param}")
        
        # Validate parameter types and values
        properties = param_schema.get("properties", {})
        for param_name, param_value in parameters.items():
            if param_name in properties:
                param_def = properties[param_name]
                param_type = param_def.get("type")
                
                # Basic type validation
                if param_type == "string" and not isinstance(param_value, str):
                    errors.append(f"Parameter {param_name} must be a string")
                elif param_type == "integer" and not isinstance(param_value, int):
                    errors.append(f"Parameter {param_name} must be an integer")
                elif param_type == "number" and not isinstance(param_value, (int, float)):
                    errors.append(f"Parameter {param_name} must be a number")
                elif param_type == "boolean" and not isinstance(param_value, bool):
                    errors.append(f"Parameter {param_name} must be a boolean")
                elif param_type == "array" and not isinstance(param_value, list):
                    errors.append(f"Parameter {param_name} must be an array")
                elif param_type == "object" and not isinstance(param_value, dict):
                    errors.append(f"Parameter {param_name} must be an object")
                else:
                    sanitized_params[param_name] = param_value
            else:
                # Unknown parameter - include with warning
                logger.warning(f"Unknown parameter {param_name} for tool {tool_name}")
                sanitized_params[param_name] = param_value
        
        # Custom validation if registered
        if tool_name in self._tool_validators:
            try:
                custom_result = self._tool_validators[tool_name](parameters)
                if not custom_result.get("valid", True):
                    errors.extend(custom_result.get("errors", []))
            except Exception as e:
                errors.append(f"Custom validation error: {str(e)}")
        
        return ToolValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            sanitized_params=sanitized_params if len(errors) == 0 else None
        )
    
    def register_tool_validator(self, tool_name: str, validator: callable) -> None:
        """Register a custom validator for a tool."""
        self._tool_validators[tool_name] = validator
        logger.debug(f"Registered custom validator for tool: {tool_name}")
    
    def get_tool_info(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a tool."""
        tool = self.get_tool(tool_name)
        if not tool:
            return None
        
        if isinstance(tool, MCPTool):
            return {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
                "server_name": tool.server_name,
                "auto_approved": tool.auto_approved,
                "type": "mcp"
            }
        else:
            func_def = tool.get("function", {})
            return {
                "name": func_def.get("name"),
                "description": func_def.get("description"),
                "parameters": func_def.get("parameters", {}),
                "type": "builtin"
            }
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """List all tools with their basic information."""
        tools_info = []
        
        for tool_name in self.get_all_tools():
            info = self.get_tool_info(tool_name)
            if info:
                tools_info.append(info)
        
        return tools_info
    
    def search_tools(self, query: str) -> List[Dict[str, Any]]:
        """Search for tools by name or description."""
        query_lower = query.lower()
        matching_tools = []
        
        for tool_info in self.list_tools():
            name = tool_info.get("name", "").lower()
            description = tool_info.get("description", "").lower()
            
            if query_lower in name or query_lower in description:
                matching_tools.append(tool_info)
        
        return matching_tools
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get registry statistics."""
        return {
            "total_tools": len(self.get_all_tools()),
            "mcp_tools": len(self.mcp_tools),
            "builtin_tools": len(self.builtin_tools),
            "servers_with_tools": len(set(tool.server_name for tool in self.mcp_tools.values())),
            "auto_approved_tools": len([tool for tool in self.mcp_tools.values() if tool.auto_approved])
        }