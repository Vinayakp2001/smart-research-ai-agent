"""Enhanced agent with MCP integration and workflow capabilities."""

import asyncio
import json
import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from datetime import datetime

from .core import LLMAgent, AgentResponse
from .tools_interface import UnifiedToolInterface, ToolInfo
from ..llm.base import Message, ToolCall
from ..mcp import MCPIntegration, MCPToolResult

logger = logging.getLogger(__name__)


@dataclass
class EnhancedAgentResponse(AgentResponse):
    """Enhanced response with additional MCP and workflow information."""
    mcp_tools_used: List[str] = None
    workflow_steps: List[Dict[str, Any]] = None
    execution_stats: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.mcp_tools_used is None:
            self.mcp_tools_used = []
        if self.workflow_steps is None:
            self.workflow_steps = []
        if self.execution_stats is None:
            self.execution_stats = {}


class EnhancedLLMAgent(LLMAgent):
    """Enhanced LLM agent with MCP integration and workflow capabilities."""
    
    def __init__(self, llm_provider: str = None, enable_mcp: bool = True, 
                 mcp_config_path: str = ".kiro/settings/mcp.json"):
        # Set MCP attributes before parent initialization
        self.enable_mcp = enable_mcp
        self.mcp_integration: Optional[MCPIntegration] = None
        self.mcp_config_path = mcp_config_path
        self._mcp_initialized = False
        
        # Initialize parent class
        super().__init__(llm_provider)
        
        # Enhanced features
        self.unified_tools: List[Dict[str, Any]] = []
        self.tool_execution_history: List[Dict[str, Any]] = []
        self.tool_interface = UnifiedToolInterface()
        
        # Initialize MCP if enabled
        if self.enable_mcp:
            asyncio.create_task(self._initialize_mcp())
    
    async def _initialize_mcp(self) -> None:
        """Initialize MCP integration asynchronously."""
        try:
            # Create MCP integration with built-in tool executor
            self.mcp_integration = MCPIntegration(
                config_path=self.mcp_config_path,
                builtin_executor=self._execute_builtin_tool
            )
            
            # Initialize MCP
            success = await self.mcp_integration.initialize()
            if success:
                # Register built-in tools with MCP and tool interface
                self.mcp_integration.register_builtin_tools(self.tools)
                self.tool_interface.register_builtin_tools(self.tools)
                
                # Update unified tools
                self._update_unified_tools()
                
                self._mcp_initialized = True
                logger.info("MCP integration initialized successfully")
            else:
                logger.warning("MCP initialization failed, falling back to built-in tools only")
                
        except Exception as e:
            logger.error(f"Failed to initialize MCP: {e}")
            self.enable_mcp = False
    
    def _update_unified_tools(self) -> None:
        """Update the unified tools list combining built-in and MCP tools."""
        if self.mcp_integration and self._mcp_initialized:
            # Get all tools from MCP integration (includes both built-in and MCP)
            self.unified_tools = self.mcp_integration.get_tools_for_llm()
            
            # Update tool interface with MCP tools
            mcp_tools = self.mcp_integration.get_mcp_tools() if hasattr(self.mcp_integration, 'get_mcp_tools') else {}
            self.tool_interface.update_mcp_tools(mcp_tools)
        else:
            # Fall back to built-in tools only
            self.unified_tools = self.tools.copy()
            self.tool_interface.register_builtin_tools(self.tools)
        
        logger.debug(f"Updated unified tools: {len(self.unified_tools)} tools available")
    
    def _create_system_prompt(self) -> str:
        """Create enhanced system prompt with MCP tool information."""
        base_prompt = super()._create_system_prompt()
        
        if not self.enable_mcp or not self._mcp_initialized:
            return base_prompt
        
        # Add MCP-specific information to the prompt
        mcp_info = """

Enhanced Capabilities:
- This agent has access to Model Context Protocol (MCP) tools in addition to built-in tools
- MCP tools provide extended functionality and may have different capabilities than built-in equivalents
- The agent will automatically choose the best available tool for each task
- If an MCP tool fails, the agent may fall back to built-in alternatives when available

Tool Selection Guidelines:
- Prefer MCP tools when available as they may offer enhanced functionality
- Use built-in tools as reliable fallbacks
- Always validate tool parameters before execution
- Report any tool execution issues clearly to the user"""
        
        return base_prompt + mcp_info
    
    async def _execute_builtin_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Any:
        """Execute a built-in tool (used as fallback for MCP)."""
        # Create a mock ToolCall object for compatibility
        mock_tool_call = type('ToolCall', (), {
            'name': tool_name,
            'arguments': parameters,
            'id': f"builtin_{datetime.now().timestamp()}"
        })()
        
        # Use parent class tool execution
        result = self._execute_tool(mock_tool_call)
        
        if result.get("success"):
            return result.get("result")
        else:
            raise Exception(result.get("error", "Built-in tool execution failed"))
    
    async def _execute_tool_async(self, tool_call: ToolCall) -> Dict[str, Any]:
        """Execute a tool call asynchronously with MCP integration."""
        tool_name = tool_call.name
        args = tool_call.arguments
        
        execution_start = datetime.now()
        
        try:
            # Try MCP execution first if available
            if self.enable_mcp and self._mcp_initialized and self.mcp_integration:
                mcp_result = await self.mcp_integration.execute_tool(tool_name, args)
                
                if mcp_result.success:
                    execution_time = (datetime.now() - execution_start).total_seconds()
                    
                    result = {
                        "success": True,
                        "result": mcp_result.result,
                        "tool": tool_name,
                        "execution_type": "mcp",
                        "server_name": mcp_result.server_name,
                        "execution_time": execution_time
                    }
                    
                    # Track MCP tool usage
                    self.tool_execution_history.append({
                        "tool_name": tool_name,
                        "execution_type": "mcp",
                        "success": True,
                        "timestamp": execution_start.isoformat(),
                        "execution_time": execution_time
                    })
                    
                    return result
                else:
                    logger.warning(f"MCP execution failed for {tool_name}: {mcp_result.error}")
            
            # Fall back to built-in tool execution
            builtin_result = self._execute_tool(tool_call)
            execution_time = (datetime.now() - execution_start).total_seconds()
            
            # Add execution metadata
            builtin_result["execution_type"] = "builtin"
            builtin_result["execution_time"] = execution_time
            
            # Track built-in tool usage
            self.tool_execution_history.append({
                "tool_name": tool_name,
                "execution_type": "builtin",
                "success": builtin_result.get("success", False),
                "timestamp": execution_start.isoformat(),
                "execution_time": execution_time
            })
            
            return builtin_result
            
        except Exception as e:
            execution_time = (datetime.now() - execution_start).total_seconds()
            
            # Track failed execution
            self.tool_execution_history.append({
                "tool_name": tool_name,
                "execution_type": "error",
                "success": False,
                "error": str(e),
                "timestamp": execution_start.isoformat(),
                "execution_time": execution_time
            })
            
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name,
                "execution_type": "error",
                "execution_time": execution_time
            }
    
    async def process_query_async(self, query: str, max_iterations: int = 5) -> EnhancedAgentResponse:
        """Process a user query asynchronously with enhanced capabilities."""
        print(f"🤖 Processing query with enhanced agent: {query}")
        
        # Ensure MCP is initialized if enabled
        if self.enable_mcp and not self._mcp_initialized:
            print("⏳ Initializing MCP integration...")
            await self._initialize_mcp()
        
        # Add user message to conversation
        user_message = Message(role="user", content=query)
        self.conversation_history.append(user_message)
        
        # Create messages for LLM (system + conversation)
        messages = [Message(role="system", content=self.system_prompt)]
        messages.extend(self.conversation_history)
        
        tool_calls_made = []
        mcp_tools_used = []
        workflow_steps = []
        
        try:
            for iteration in range(max_iterations):
                print(f"🔄 Iteration {iteration + 1}/{max_iterations}")
                
                # Use unified tools (built-in + MCP)
                current_tools = self.unified_tools if self._mcp_initialized else self.tools
                
                # Get response from LLM
                response = self.llm.generate_response(messages, tools=current_tools)
                
                # Add assistant message to conversation
                assistant_message = Message(
                    role="assistant", 
                    content=response.content,
                    tool_calls=response.tool_calls
                )
                self.conversation_history.append(assistant_message)
                
                # If no tool calls, we're done
                if not response.tool_calls:
                    print("✅ No more tool calls needed")
                    break
                
                # Execute tool calls asynchronously
                for tool_call in response.tool_calls:
                    print(f"🔧 Executing tool: {tool_call.name}")
                    
                    # Record workflow step
                    step = {
                        "step": len(workflow_steps) + 1,
                        "tool": tool_call.name,
                        "arguments": tool_call.arguments,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    tool_result = await self._execute_tool_async(tool_call)
                    
                    # Update workflow step with result
                    step["success"] = tool_result.get("success", False)
                    step["execution_type"] = tool_result.get("execution_type", "unknown")
                    step["execution_time"] = tool_result.get("execution_time", 0)
                    
                    if tool_result.get("execution_type") == "mcp":
                        mcp_tools_used.append(tool_call.name)
                    
                    workflow_steps.append(step)
                    
                    # Record tool call
                    tool_calls_made.append({
                        "tool": tool_call.name,
                        "arguments": tool_call.arguments,
                        "result": tool_result,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    # Add tool result to conversation
                    tool_message = Message(
                        role="tool",
                        content=json.dumps(tool_result),
                        tool_call_id=tool_call.id
                    )
                    self.conversation_history.append(tool_message)
                
                # Update messages for next iteration
                messages = [Message(role="system", content=self.system_prompt)]
                messages.extend(self.conversation_history)
            
            # Get final response
            final_response = self.llm.generate_response(messages)
            
            # Get execution statistics
            execution_stats = {}
            if self.mcp_integration:
                execution_stats = self.mcp_integration.get_execution_stats()
            
            return EnhancedAgentResponse(
                content=final_response.content,
                tool_calls_made=tool_calls_made,
                success=True,
                mcp_tools_used=list(set(mcp_tools_used)),
                workflow_steps=workflow_steps,
                execution_stats=execution_stats
            )
        
        except Exception as e:
            return EnhancedAgentResponse(
                content=f"Error processing query: {str(e)}",
                tool_calls_made=tool_calls_made,
                success=False,
                error=str(e),
                mcp_tools_used=list(set(mcp_tools_used)),
                workflow_steps=workflow_steps
            )
    
    def process_query(self, query: str, max_iterations: int = 5) -> EnhancedAgentResponse:
        """Synchronous wrapper for process_query_async."""
        # Check if we're already in an event loop
        try:
            loop = asyncio.get_running_loop()
            # If we're in a loop, we need to run in a new thread or handle differently
            # For now, fall back to synchronous processing
            logger.warning("Already in event loop, falling back to synchronous processing")
            return self._process_query_sync(query, max_iterations)
        except RuntimeError:
            # No event loop running, we can create one
            return asyncio.run(self.process_query_async(query, max_iterations))
    
    def _process_query_sync(self, query: str, max_iterations: int = 5) -> EnhancedAgentResponse:
        """Synchronous processing fallback (without MCP features)."""
        logger.info("Processing query synchronously without MCP features")
        
        # Use parent class processing
        base_response = super().process_query(query, max_iterations)
        
        # Convert to enhanced response
        return EnhancedAgentResponse(
            content=base_response.content,
            tool_calls_made=base_response.tool_calls_made,
            success=base_response.success,
            error=base_response.error,
            mcp_tools_used=[],
            workflow_steps=[],
            execution_stats={}
        )
    
    def get_mcp_status(self) -> Dict[str, Any]:
        """Get MCP integration status."""
        if not self.enable_mcp:
            return {"enabled": False, "status": "disabled"}
        
        if not self._mcp_initialized or not self.mcp_integration:
            return {"enabled": True, "status": "not_initialized"}
        
        server_status = self.mcp_integration.get_server_status()
        tool_stats = self.mcp_integration.get_tool_registry_stats()
        execution_stats = self.mcp_integration.get_execution_stats()
        
        return {
            "enabled": True,
            "status": "initialized",
            "servers": server_status,
            "tools": tool_stats,
            "execution": execution_stats
        }
    
    def get_available_tools_info(self) -> Dict[str, Any]:
        """Get information about all available tools."""
        base_info = {
            "builtin_tools": len(self.tools),
            "total_tools": len(self.unified_tools),
            "mcp_enabled": self.enable_mcp,
            "mcp_initialized": self._mcp_initialized
        }
        
        # Add tool interface statistics
        tool_stats = self.tool_interface.get_statistics()
        base_info.update(tool_stats)
        
        if self.mcp_integration and self._mcp_initialized:
            base_info["mcp_tools_list"] = self.mcp_integration.list_available_tools()
        
        return base_info
    
    def search_tools(self, query: str) -> List[ToolInfo]:
        """Search for available tools by name or description."""
        return self.tool_interface.search_tools(query)
    
    def get_tools_by_category(self, category: str) -> List[ToolInfo]:
        """Get tools by category (search, analysis, automation, utility, other)."""
        return self.tool_interface.get_tools_by_category(category)
    
    def get_recommended_tools(self, task_description: str) -> List[ToolInfo]:
        """Get recommended tools based on task description."""
        return self.tool_interface.get_recommended_tools(task_description)
    
    def get_tool_categories(self) -> Dict[str, List[str]]:
        """Get all tool categories with their tools."""
        return self.tool_interface.get_tool_categories()
    
    def get_tool_info(self, tool_name: str) -> Optional[ToolInfo]:
        """Get detailed information about a specific tool."""
        return self.tool_interface.get_tool_info(tool_name)
    
    def get_execution_history(self) -> List[Dict[str, Any]]:
        """Get tool execution history."""
        return self.tool_execution_history.copy()
    
    def clear_execution_history(self) -> None:
        """Clear tool execution history."""
        self.tool_execution_history.clear()
        if self.mcp_integration:
            # Clear MCP execution history as well
            self.mcp_integration.executor.clear_execution_history()
    
    async def shutdown(self) -> None:
        """Shutdown the enhanced agent and clean up resources."""
        if self.mcp_integration:
            await self.mcp_integration.shutdown()
        logger.info("Enhanced agent shutdown complete")