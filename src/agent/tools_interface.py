"""Unified tool interface for managing built-in and MCP tools."""

import logging
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ToolInfo:
    """Information about a tool."""
    name: str
    description: str
    parameters: Dict[str, Any]
    tool_type: str  # "builtin" or "mcp"
    server_name: Optional[str] = None
    auto_approved: bool = False


class UnifiedToolInterface:
    """Unified interface for managing both built-in and MCP tools."""
    
    def __init__(self):
        self.builtin_tools: Dict[str, Dict[str, Any]] = {}
        self.mcp_tools: Dict[str, Any] = {}  # Will be populated by MCP integration
        self._tool_categories: Dict[str, List[str]] = {
            "search": [],
            "analysis": [],
            "automation": [],
            "utility": [],
            "other": []
        }
    
    def register_builtin_tools(self, tools: List[Dict[str, Any]]) -> None:
        """Register built-in tools."""
        for tool in tools:
            func_info = tool.get("function", {})
            tool_name = func_info.get("name")
            
            if tool_name:
                self.builtin_tools[tool_name] = tool
                self._categorize_tool(tool_name, func_info.get("description", ""))
                logger.debug(f"Registered built-in tool: {tool_name}")
    
    def update_mcp_tools(self, mcp_tools: Dict[str, Any]) -> None:
        """Update MCP tools from MCP integration."""
        self.mcp_tools = mcp_tools
        
        # Re-categorize all tools
        self._recategorize_tools()
        
        logger.debug(f"Updated MCP tools: {len(mcp_tools)} tools")
    
    def _categorize_tool(self, tool_name: str, description: str) -> None:
        """Categorize a tool based on its name and description."""
        name_lower = tool_name.lower()
        desc_lower = description.lower()
        
        # Clear tool from all categories first
        for category in self._tool_categories:
            if tool_name in self._tool_categories[category]:
                self._tool_categories[category].remove(tool_name)
        
        # Categorize based on keywords
        if any(keyword in name_lower or keyword in desc_lower 
               for keyword in ["search", "find", "query", "lookup"]):
            self._tool_categories["search"].append(tool_name)
        elif any(keyword in name_lower or keyword in desc_lower 
                 for keyword in ["analyze", "calculate", "process", "execute", "python"]):
            self._tool_categories["analysis"].append(tool_name)
        elif any(keyword in name_lower or keyword in desc_lower 
                 for keyword in ["navigate", "click", "fill", "browser", "page"]):
            self._tool_categories["automation"].append(tool_name)
        elif any(keyword in name_lower or keyword in desc_lower 
                 for keyword in ["file", "directory", "read", "write", "list"]):
            self._tool_categories["utility"].append(tool_name)
        else:
            self._tool_categories["other"].append(tool_name)
    
    def _recategorize_tools(self) -> None:
        """Recategorize all tools."""
        # Clear categories
        for category in self._tool_categories:
            self._tool_categories[category].clear()
        
        # Recategorize built-in tools
        for tool_name, tool_def in self.builtin_tools.items():
            func_info = tool_def.get("function", {})
            self._categorize_tool(tool_name, func_info.get("description", ""))
        
        # Recategorize MCP tools
        for tool_name, tool_info in self.mcp_tools.items():
            if hasattr(tool_info, 'description'):
                self._categorize_tool(tool_name, tool_info.description)
            elif isinstance(tool_info, dict):
                self._categorize_tool(tool_name, tool_info.get("description", ""))
    
    def get_all_tools(self) -> List[ToolInfo]:
        """Get information about all available tools."""
        tools = []
        
        # Add built-in tools
        for tool_name, tool_def in self.builtin_tools.items():
            func_info = tool_def.get("function", {})
            tools.append(ToolInfo(
                name=tool_name,
                description=func_info.get("description", ""),
                parameters=func_info.get("parameters", {}),
                tool_type="builtin"
            ))
        
        # Add MCP tools
        for tool_name, tool_info in self.mcp_tools.items():
            if hasattr(tool_info, 'description'):
                # MCPTool object
                tools.append(ToolInfo(
                    name=tool_name,
                    description=tool_info.description,
                    parameters=tool_info.parameters,
                    tool_type="mcp",
                    server_name=tool_info.server_name,
                    auto_approved=tool_info.auto_approved
                ))
            elif isinstance(tool_info, dict):
                # Dictionary format
                tools.append(ToolInfo(
                    name=tool_name,
                    description=tool_info.get("description", ""),
                    parameters=tool_info.get("parameters", {}),
                    tool_type="mcp",
                    server_name=tool_info.get("server_name"),
                    auto_approved=tool_info.get("auto_approved", False)
                ))
        
        return tools
    
    def get_tools_by_category(self, category: str) -> List[ToolInfo]:
        """Get tools by category."""
        if category not in self._tool_categories:
            return []
        
        tool_names = self._tool_categories[category]
        all_tools = {tool.name: tool for tool in self.get_all_tools()}
        
        return [all_tools[name] for name in tool_names if name in all_tools]
    
    def get_tool_categories(self) -> Dict[str, List[str]]:
        """Get all tool categories with their tools."""
        return self._tool_categories.copy()
    
    def search_tools(self, query: str) -> List[ToolInfo]:
        """Search for tools by name or description."""
        query_lower = query.lower()
        matching_tools = []
        
        for tool in self.get_all_tools():
            if (query_lower in tool.name.lower() or 
                query_lower in tool.description.lower()):
                matching_tools.append(tool)
        
        return matching_tools
    
    def get_tool_info(self, tool_name: str) -> Optional[ToolInfo]:
        """Get detailed information about a specific tool."""
        for tool in self.get_all_tools():
            if tool.name == tool_name:
                return tool
        return None
    
    def get_recommended_tools(self, task_description: str) -> List[ToolInfo]:
        """Get recommended tools based on task description."""
        task_lower = task_description.lower()
        recommended = []
        
        # Simple keyword-based recommendation
        if any(keyword in task_lower for keyword in ["search", "find", "lookup", "information"]):
            recommended.extend(self.get_tools_by_category("search"))
        
        if any(keyword in task_lower for keyword in ["analyze", "calculate", "process", "code"]):
            recommended.extend(self.get_tools_by_category("analysis"))
        
        if any(keyword in task_lower for keyword in ["website", "page", "browser", "navigate"]):
            recommended.extend(self.get_tools_by_category("automation"))
        
        if any(keyword in task_lower for keyword in ["file", "directory", "read", "write"]):
            recommended.extend(self.get_tools_by_category("utility"))
        
        # Remove duplicates while preserving order
        seen = set()
        unique_recommended = []
        for tool in recommended:
            if tool.name not in seen:
                seen.add(tool.name)
                unique_recommended.append(tool)
        
        return unique_recommended
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about available tools."""
        all_tools = self.get_all_tools()
        builtin_count = sum(1 for tool in all_tools if tool.tool_type == "builtin")
        mcp_count = sum(1 for tool in all_tools if tool.tool_type == "mcp")
        
        category_stats = {}
        for category, tools in self._tool_categories.items():
            category_stats[category] = len(tools)
        
        return {
            "total_tools": len(all_tools),
            "builtin_tools": builtin_count,
            "mcp_tools": mcp_count,
            "categories": category_stats,
            "auto_approved_mcp_tools": sum(1 for tool in all_tools 
                                         if tool.tool_type == "mcp" and tool.auto_approved)
        }