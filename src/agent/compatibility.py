"""Backward compatibility layer for existing agent usage."""

import logging
import sys
import os
from typing import Optional, Dict, Any

# Add src to path for absolute imports
if 'src' not in sys.path:
    src_path = os.path.join(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, src_path)

try:
    from .core import LLMAgent, AgentResponse
    from .enhanced import EnhancedLLMAgent, EnhancedAgentResponse
except ImportError:
    # Fallback for import issues
    LLMAgent = None
    AgentResponse = None
    EnhancedLLMAgent = None
    EnhancedAgentResponse = None

logger = logging.getLogger(__name__)


def create_agent(llm_provider: str = None, enhanced: bool = True, 
                 enable_mcp: bool = True, **kwargs) -> LLMAgent:
    """
    Factory function to create an agent with backward compatibility.
    
    Args:
        llm_provider: LLM provider to use
        enhanced: Whether to use EnhancedLLMAgent (default: True)
        enable_mcp: Whether to enable MCP integration (default: True)
        **kwargs: Additional arguments for agent initialization
    
    Returns:
        LLMAgent or EnhancedLLMAgent instance
    """
    if enhanced:
        try:
            return EnhancedLLMAgent(
                llm_provider=llm_provider,
                enable_mcp=enable_mcp,
                **kwargs
            )
        except Exception as e:
            logger.warning(f"Failed to create enhanced agent: {e}")
            logger.info("Falling back to basic LLMAgent")
            return LLMAgent(llm_provider=llm_provider)
    else:
        return LLMAgent(llm_provider=llm_provider)


class AgentWrapper:
    """
    Wrapper class that provides a unified interface for both agent types.
    
    This ensures that existing code using LLMAgent continues to work
    while optionally providing enhanced features.
    """
    
    def __init__(self, llm_provider: str = None, auto_enhance: bool = True):
        """
        Initialize agent wrapper.
        
        Args:
            llm_provider: LLM provider to use
            auto_enhance: Automatically use enhanced agent if available
        """
        self.auto_enhance = auto_enhance
        
        if auto_enhance:
            try:
                self.agent = EnhancedLLMAgent(llm_provider=llm_provider)
                self.is_enhanced = True
                logger.info("Using enhanced agent with MCP integration")
            except Exception as e:
                logger.warning(f"Enhanced agent not available: {e}")
                self.agent = LLMAgent(llm_provider=llm_provider)
                self.is_enhanced = False
                logger.info("Using basic LLM agent")
        else:
            self.agent = LLMAgent(llm_provider=llm_provider)
            self.is_enhanced = False
    
    def process_query(self, query: str, max_iterations: int = 5) -> AgentResponse:
        """Process a query using the wrapped agent."""
        response = self.agent.process_query(query, max_iterations)
        
        # Convert enhanced response to basic response if needed for compatibility
        if isinstance(response, EnhancedAgentResponse):
            return AgentResponse(
                content=response.content,
                tool_calls_made=response.tool_calls_made,
                success=response.success,
                error=response.error
            )
        
        return response
    
    def process_query_enhanced(self, query: str, max_iterations: int = 5) -> Dict[str, Any]:
        """
        Process a query and return enhanced information if available.
        
        Returns a dictionary with all available information about the execution.
        """
        if self.is_enhanced:
            response = self.agent.process_query(query, max_iterations)
            
            if isinstance(response, EnhancedAgentResponse):
                return {
                    "content": response.content,
                    "tool_calls_made": response.tool_calls_made,
                    "success": response.success,
                    "error": response.error,
                    "mcp_tools_used": response.mcp_tools_used,
                    "workflow_steps": response.workflow_steps,
                    "execution_stats": response.execution_stats,
                    "enhanced": True
                }
        
        # Fall back to basic response
        response = self.agent.process_query(query, max_iterations)
        return {
            "content": response.content,
            "tool_calls_made": response.tool_calls_made,
            "success": response.success,
            "error": response.error,
            "enhanced": False
        }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get information about agent capabilities."""
        capabilities = {
            "enhanced": self.is_enhanced,
            "basic_tools": True,
            "mcp_integration": False,
            "workflow_support": False,
            "tool_categories": False
        }
        
        if self.is_enhanced and hasattr(self.agent, 'get_mcp_status'):
            mcp_status = self.agent.get_mcp_status()
            capabilities["mcp_integration"] = mcp_status.get("enabled", False)
            capabilities["workflow_support"] = True
            capabilities["tool_categories"] = True
        
        return capabilities
    
    def clear_history(self):
        """Clear conversation history."""
        self.agent.clear_history()
    
    def get_history(self):
        """Get conversation history."""
        return self.agent.get_history()
    
    # Enhanced methods (only available if using enhanced agent)
    def search_tools(self, query: str):
        """Search for tools (enhanced feature)."""
        if self.is_enhanced and hasattr(self.agent, 'search_tools'):
            return self.agent.search_tools(query)
        else:
            logger.warning("Tool search not available in basic agent")
            return []
    
    def get_tool_categories(self):
        """Get tool categories (enhanced feature)."""
        if self.is_enhanced and hasattr(self.agent, 'get_tool_categories'):
            return self.agent.get_tool_categories()
        else:
            logger.warning("Tool categories not available in basic agent")
            return {}
    
    def get_recommended_tools(self, task_description: str):
        """Get recommended tools (enhanced feature)."""
        if self.is_enhanced and hasattr(self.agent, 'get_recommended_tools'):
            return self.agent.get_recommended_tools(task_description)
        else:
            logger.warning("Tool recommendations not available in basic agent")
            return []


# Backward compatibility aliases
def create_llm_agent(llm_provider: str = None) -> LLMAgent:
    """Legacy function name for creating basic LLM agent."""
    return LLMAgent(llm_provider=llm_provider)


def create_enhanced_agent(llm_provider: str = None, enable_mcp: bool = True) -> EnhancedLLMAgent:
    """Create enhanced agent with explicit parameters."""
    return EnhancedLLMAgent(llm_provider=llm_provider, enable_mcp=enable_mcp)


# OpenAI Agents Pattern Integration
try:
    from .openai_patterns import (
        OpenAIAgent, AgentOrchestrator, AgentRole, AgentCapability, 
        AgentContext, ConversationManager, ToolExecutor
    )
    _openai_patterns_available = True
except ImportError as e:
    print(f"Warning: OpenAI patterns not available: {e}")
    # Create dummy classes for compatibility
    OpenAIAgent = None
    AgentOrchestrator = None
    AgentRole = None
    AgentCapability = None
    AgentContext = None
    ConversationManager = None
    ToolExecutor = None
    _openai_patterns_available = False


class EnhancedAgentToolExecutor:
    """Tool executor adapter for EnhancedLLMAgent."""
    
    def __init__(self, enhanced_agent: EnhancedLLMAgent):
        self.enhanced_agent = enhanced_agent
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tool through EnhancedLLMAgent."""
        try:
            # Create a mock ToolCall for compatibility
            mock_tool_call = type('ToolCall', (), {
                'name': tool_name,
                'arguments': parameters,
                'id': f"compat_{tool_name}"
            })()
            
            # Execute through enhanced agent
            result = await self.enhanced_agent._execute_tool_async(mock_tool_call)
            
            return {
                "success": result.get("success", True),
                "result": result.get("result"),
                "error": result.get("error"),
                "execution_type": result.get("execution_type", "enhanced_agent")
            }
            
        except Exception as e:
            return {
                "success": False,
                "result": None,
                "error": str(e),
                "execution_type": "error"
            }


class OpenAIEnhancedAgent:
    """Integration of OpenAI Agents patterns with EnhancedLLMAgent."""
    
    def __init__(
        self,
        name: str = "enhanced_openai_agent",
        llm_provider: str = None,
        enable_mcp: bool = True,
        mcp_config_path: str = ".kiro/settings/mcp.json"
    ):
        if not _openai_patterns_available:
            raise ImportError("OpenAI patterns not available - cannot create OpenAIEnhancedAgent")
        # Initialize enhanced agent
        self.enhanced_agent = EnhancedLLMAgent(
            llm_provider=llm_provider,
            enable_mcp=enable_mcp,
            mcp_config_path=mcp_config_path
        )
        
        # Create tool executor adapter
        self.tool_executor = EnhancedAgentToolExecutor(self.enhanced_agent)
        
        # Create OpenAI agent capabilities based on available tools
        self.capabilities = self._create_capabilities_from_tools()
        
        # Initialize OpenAI agent
        self.openai_agent = OpenAIAgent(
            name=name,
            role=AgentRole.ORCHESTRATOR,
            llm_provider=self.enhanced_agent.llm,
            capabilities=self.capabilities,
            tool_executor=self.tool_executor,
            system_prompt=self._create_integrated_system_prompt()
        )
        
        # Initialize orchestrator
        self.orchestrator = AgentOrchestrator(
            llm_provider=self.enhanced_agent.llm,
            tool_executor=self.tool_executor
        )
        
        # Register self with orchestrator
        self.orchestrator.register_agent(self.openai_agent)
        
        logger.info(f"OpenAI Enhanced Agent '{name}' initialized successfully")
    
    def _create_capabilities_from_tools(self) -> list:
        """Create agent capabilities based on available tools."""
        
        # Get tool information from enhanced agent
        tool_info = self.enhanced_agent.get_available_tools_info()
        
        capabilities = []
        
        # Create capabilities based on tool categories
        tool_categories = self.enhanced_agent.get_tool_categories()
        
        for category, tools in tool_categories.items():
            if tools:  # Only create capability if tools exist
                capabilities.append(AgentCapability(
                    name=f"{category}_capability",
                    description=f"Capability for {category} operations",
                    tools=tools,
                    specialization=category
                ))
        
        # Add a general capability if no specific categories
        if not capabilities:
            capabilities.append(AgentCapability(
                name="general_capability",
                description="General purpose tool execution",
                tools=["web_search", "python_executor", "navigate_to"],
                specialization="general"
            ))
        
        return capabilities
    
    def _create_integrated_system_prompt(self) -> str:
        """Create system prompt that integrates both agent approaches."""
        
        base_prompt = self.enhanced_agent._create_system_prompt()
        
        openai_additions = """

OpenAI Agents Integration:
- This agent follows OpenAI Agents Python patterns for structured interactions
- Maintains conversation context and state across interactions
- Supports multi-agent coordination and workflow orchestration
- Provides enhanced tool execution with performance tracking
- Uses structured conversation management for better user experience

Enhanced Capabilities:
- MCP (Model Context Protocol) tool integration when available
- Workflow planning and execution for complex multi-step tasks
- Intelligent tool selection and fallback mechanisms
- Comprehensive execution statistics and performance monitoring
"""
        
        return base_prompt + openai_additions
    
    async def process_request(
        self,
        request: str,
        context: Optional[AgentContext] = None,
        use_workflow: bool = True
    ) -> Dict[str, Any]:
        """Process request using integrated OpenAI patterns and enhanced capabilities."""
        
        logger.info(f"Processing request with OpenAI Enhanced Agent: {request[:100]}...")
        
        try:
            if use_workflow and len(request.split()) > 10:  # Use workflow for complex requests
                # Process through orchestrator for complex requests
                result = await self.orchestrator.process_complex_request(request, context)
            else:
                # Process through OpenAI agent for simpler requests
                result = await self.openai_agent.process_request(request, context)
            
            # Enhance result with additional information
            if result.get("success"):
                result["enhanced_agent_stats"] = self.enhanced_agent.get_available_tools_info()
                result["mcp_status"] = self.enhanced_agent.get_mcp_status()
            
            return result
            
        except Exception as e:
            logger.error(f"Request processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "context": context
            }
    
    async def process_query_enhanced(
        self,
        query: str,
        max_iterations: int = 5
    ) -> EnhancedAgentResponse:
        """Process query using enhanced agent directly (for backward compatibility)."""
        
        return await self.enhanced_agent.process_query_async(query, max_iterations)
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics from all integrated components."""
        
        return {
            "openai_agent_stats": self.openai_agent.get_performance_stats(),
            "orchestrator_stats": self.orchestrator.get_orchestrator_stats(),
            "enhanced_agent_stats": self.enhanced_agent.get_available_tools_info(),
            "mcp_status": self.enhanced_agent.get_mcp_status(),
            "tool_execution_history": len(self.enhanced_agent.get_execution_history()),
            "capabilities": [
                {
                    "name": cap.name,
                    "description": cap.description,
                    "tools": cap.tools,
                    "specialization": cap.specialization
                }
                for cap in self.capabilities
            ]
        }
    
    async def shutdown(self) -> None:
        """Shutdown all integrated components."""
        await self.enhanced_agent.shutdown()
        logger.info("OpenAI Enhanced Agent shutdown complete")


def create_openai_enhanced_agent(
    name: str = "integrated_agent",
    llm_provider: str = None,
    enable_mcp: bool = True
) -> OpenAIEnhancedAgent:
    """Factory function to create an integrated OpenAI Enhanced Agent."""
    
    return OpenAIEnhancedAgent(
        name=name,
        llm_provider=llm_provider,
        enable_mcp=enable_mcp
    )