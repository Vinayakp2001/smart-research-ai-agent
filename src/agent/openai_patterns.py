"""OpenAI Agents Python patterns integration."""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional, Union, Callable, Protocol
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

import sys
import os
# Add src to path for absolute imports
if 'src' not in sys.path:
    src_path = os.path.join(os.path.dirname(os.path.dirname(__file__)))
    sys.path.insert(0, src_path)

try:
    from llm.base import BaseLLM, Message, ToolCall, LLMResponse
    from workflow.models import WorkflowPlan, WorkflowStep, WorkflowResult
    from workflow.planner import WorkflowPlanner
    from workflow.executor import WorkflowExecutor
except ImportError as e:
    # Fallback for when imports fail
    print(f"Warning: Some imports failed: {e}")
    BaseLLM = None
    Message = None
    ToolCall = None
    LLMResponse = None
    WorkflowPlan = None
    WorkflowStep = None
    WorkflowResult = None
    WorkflowPlanner = None
    WorkflowExecutor = None

logger = logging.getLogger(__name__)


class AgentRole(Enum):
    """Agent roles following OpenAI Agents patterns."""
    ORCHESTRATOR = "orchestrator"
    SPECIALIST = "specialist"
    COORDINATOR = "coordinator"
    EXECUTOR = "executor"


class ConversationState(Enum):
    """Conversation state management."""
    ACTIVE = "active"
    WAITING_FOR_INPUT = "waiting_for_input"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class AgentContext:
    """Context shared between agents and conversations."""
    session_id: str
    user_id: Optional[str] = None
    conversation_state: ConversationState = ConversationState.ACTIVE
    shared_memory: Dict[str, Any] = field(default_factory=dict)
    execution_history: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentCapability:
    """Defines an agent's capability."""
    name: str
    description: str
    tools: List[str]
    specialization: Optional[str] = None
    confidence_threshold: float = 0.7


class ToolExecutor(Protocol):
    """Protocol for tool execution."""
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with given parameters."""
        ...


@dataclass
class ConversationTurn:
    """Represents a single turn in a conversation."""
    turn_id: str
    timestamp: datetime
    role: str  # user, assistant, system, tool
    content: str
    tool_calls: List[ToolCall] = field(default_factory=list)
    tool_results: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ConversationManager:
    """Manages structured conversations following OpenAI patterns."""
    
    def __init__(self, context: AgentContext):
        self.context = context
        self.turns: List[ConversationTurn] = []
        self.current_turn: Optional[ConversationTurn] = None
        
    def start_turn(self, role: str, content: str) -> ConversationTurn:
        """Start a new conversation turn."""
        turn = ConversationTurn(
            turn_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            role=role,
            content=content
        )
        
        self.turns.append(turn)
        self.current_turn = turn
        return turn
    
    def add_tool_call(self, tool_call: ToolCall) -> None:
        """Add a tool call to the current turn."""
        if self.current_turn:
            self.current_turn.tool_calls.append(tool_call)
    
    def add_tool_result(self, tool_result: Dict[str, Any]) -> None:
        """Add a tool result to the current turn."""
        if self.current_turn:
            self.current_turn.tool_results.append(tool_result)
    
    def get_conversation_history(self, max_turns: Optional[int] = None) -> List[Message]:
        """Get conversation history as LLM messages."""
        messages = []
        turns_to_include = self.turns[-max_turns:] if max_turns else self.turns
        
        for turn in turns_to_include:
            # Add main message
            messages.append(Message(
                role=turn.role,
                content=turn.content,
                tool_calls=turn.tool_calls
            ))
            
            # Add tool results as separate messages
            for tool_result in turn.tool_results:
                messages.append(Message(
                    role="tool",
                    content=json.dumps(tool_result),
                    tool_call_id=tool_result.get("tool_call_id")
                ))
        
        return messages
    
    def get_context_summary(self) -> Dict[str, Any]:
        """Get a summary of the conversation context."""
        return {
            "total_turns": len(self.turns),
            "current_state": self.context.conversation_state.value,
            "session_id": self.context.session_id,
            "last_activity": self.turns[-1].timestamp.isoformat() if self.turns else None,
            "tool_calls_made": sum(len(turn.tool_calls) for turn in self.turns),
            "shared_memory_keys": list(self.context.shared_memory.keys())
        }


class OpenAIAgent:
    """Agent implementation following OpenAI Agents patterns."""
    
    def __init__(
        self,
        name: str,
        role: AgentRole,
        llm_provider: BaseLLM,
        capabilities: List[AgentCapability],
        tool_executor: ToolExecutor,
        system_prompt: Optional[str] = None
    ):
        self.name = name
        self.role = role
        self.llm = llm_provider
        self.capabilities = capabilities
        self.tool_executor = tool_executor
        self.system_prompt = system_prompt or self._create_default_system_prompt()
        
        # Agent state
        self.active_contexts: Dict[str, AgentContext] = {}
        self.conversation_managers: Dict[str, ConversationManager] = {}
        
        # Performance tracking
        self.execution_stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0.0,
            "tool_usage": {}
        }
    
    def _create_default_system_prompt(self) -> str:
        """Create a default system prompt based on agent role and capabilities."""
        
        capability_descriptions = []
        for cap in self.capabilities:
            tools_str = ", ".join(cap.tools)
            capability_descriptions.append(f"- {cap.name}: {cap.description} (Tools: {tools_str})")
        
        capabilities_text = "\n".join(capability_descriptions)
        
        role_descriptions = {
            AgentRole.ORCHESTRATOR: "You are an orchestrator agent responsible for coordinating complex tasks and managing workflows.",
            AgentRole.SPECIALIST: "You are a specialist agent with deep expertise in specific domains.",
            AgentRole.COORDINATOR: "You are a coordinator agent that facilitates communication between different agents.",
            AgentRole.EXECUTOR: "You are an executor agent focused on carrying out specific tasks efficiently."
        }
        
        return f"""{role_descriptions.get(self.role, "You are an AI agent.")}

Agent Name: {self.name}
Role: {self.role.value}

Capabilities:
{capabilities_text}

Instructions:
- Always consider the context and conversation history when responding
- Use tools appropriately based on your capabilities
- Provide clear, helpful responses
- Maintain conversation state and context
- Coordinate with other agents when necessary
- Follow OpenAI Agents best practices for structured interactions
"""
    
    async def process_request(
        self,
        request: str,
        context: Optional[AgentContext] = None,
        max_iterations: int = 5
    ) -> Dict[str, Any]:
        """Process a request using OpenAI Agents patterns."""
        
        start_time = datetime.now()
        self.execution_stats["total_requests"] += 1
        
        # Create or get context
        if context is None:
            context = AgentContext(session_id=str(uuid.uuid4()))
        
        # Get or create conversation manager
        if context.session_id not in self.conversation_managers:
            self.conversation_managers[context.session_id] = ConversationManager(context)
        
        conversation_manager = self.conversation_managers[context.session_id]
        
        try:
            # Start user turn
            user_turn = conversation_manager.start_turn("user", request)
            
            # Process with iterations
            for iteration in range(max_iterations):
                logger.debug(f"Agent {self.name} - Iteration {iteration + 1}")
                
                # Get conversation history
                messages = [Message(role="system", content=self.system_prompt)]
                messages.extend(conversation_manager.get_conversation_history())
                
                # Get available tools
                available_tools = self._get_available_tools()
                
                # Generate response
                response = self.llm.generate_response(
                    messages=messages,
                    tools=available_tools,
                    temperature=0.1
                )
                
                # Start assistant turn
                assistant_turn = conversation_manager.start_turn("assistant", response.content)
                
                # Handle tool calls
                if response.tool_calls:
                    for tool_call in response.tool_calls:
                        conversation_manager.add_tool_call(tool_call)
                        
                        # Execute tool
                        tool_result = await self._execute_tool_with_tracking(
                            tool_call.name,
                            tool_call.arguments,
                            tool_call.id
                        )
                        
                        conversation_manager.add_tool_result(tool_result)
                else:
                    # No more tool calls, we're done
                    break
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            self.execution_stats["successful_requests"] += 1
            self._update_average_response_time(execution_time)
            
            # Update context state
            context.conversation_state = ConversationState.COMPLETED
            
            return {
                "success": True,
                "response": response.content,
                "context": context,
                "conversation_summary": conversation_manager.get_context_summary(),
                "execution_time": execution_time,
                "iterations_used": iteration + 1
            }
            
        except Exception as e:
            logger.error(f"Agent {self.name} request processing failed: {e}")
            self.execution_stats["failed_requests"] += 1
            context.conversation_state = ConversationState.ERROR
            
            return {
                "success": False,
                "error": str(e),
                "context": context,
                "conversation_summary": conversation_manager.get_context_summary(),
                "execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _execute_tool_with_tracking(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        tool_call_id: str
    ) -> Dict[str, Any]:
        """Execute a tool with performance tracking."""
        
        start_time = datetime.now()
        
        try:
            result = await self.tool_executor.execute_tool(tool_name, parameters)
            
            # Track tool usage
            if tool_name not in self.execution_stats["tool_usage"]:
                self.execution_stats["tool_usage"][tool_name] = {"count": 0, "success": 0, "failures": 0}
            
            self.execution_stats["tool_usage"][tool_name]["count"] += 1
            
            if result.get("success", True):
                self.execution_stats["tool_usage"][tool_name]["success"] += 1
            else:
                self.execution_stats["tool_usage"][tool_name]["failures"] += 1
            
            return {
                "tool_call_id": tool_call_id,
                "tool_name": tool_name,
                "result": result,
                "success": result.get("success", True),
                "execution_time": (datetime.now() - start_time).total_seconds()
            }
            
        except Exception as e:
            if tool_name in self.execution_stats["tool_usage"]:
                self.execution_stats["tool_usage"][tool_name]["failures"] += 1
            
            return {
                "tool_call_id": tool_call_id,
                "tool_name": tool_name,
                "result": None,
                "success": False,
                "error": str(e),
                "execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    def _get_available_tools(self) -> List[Dict[str, Any]]:
        """Get available tools based on agent capabilities."""
        tools = []
        
        for capability in self.capabilities:
            for tool_name in capability.tools:
                # This would be populated with actual tool definitions
                # For now, we'll create a basic structure
                tools.append({
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": f"Tool from {capability.name} capability",
                        "parameters": {
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    }
                })
        
        return tools
    
    def _update_average_response_time(self, execution_time: float) -> None:
        """Update average response time."""
        current_avg = self.execution_stats["average_response_time"]
        total_successful = self.execution_stats["successful_requests"]
        
        if total_successful == 1:
            self.execution_stats["average_response_time"] = execution_time
        else:
            # Calculate running average
            self.execution_stats["average_response_time"] = (
                (current_avg * (total_successful - 1) + execution_time) / total_successful
            )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get agent performance statistics."""
        return self.execution_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset performance statistics."""
        self.execution_stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0.0,
            "tool_usage": {}
        }


class AgentOrchestrator:
    """Orchestrates multiple agents following OpenAI patterns."""
    
    def __init__(self, llm_provider: BaseLLM, tool_executor: ToolExecutor):
        self.llm = llm_provider
        self.tool_executor = tool_executor
        self.agents: Dict[str, OpenAIAgent] = {}
        self.workflow_planner: Optional[WorkflowPlanner] = None
        self.workflow_executor: Optional[WorkflowExecutor] = None
        
        # Initialize workflow components
        self._initialize_workflow_components()
    
    def _initialize_workflow_components(self) -> None:
        """Initialize workflow planning and execution components."""
        try:
            # Check if workflow components are available
            if WorkflowPlanner is None or WorkflowExecutor is None:
                logger.warning("Workflow components not available - imports failed")
                return
                
            # Create workflow planner
            self.workflow_planner = WorkflowPlanner(
                llm_provider=self.llm,
                available_tools=[]  # Will be populated with agent tools
            )
            
            # Create workflow executor
            self.workflow_executor = WorkflowExecutor(
                tool_executor=self._execute_agent_tool,
                llm_provider=self.llm
            )
            
            logger.info("Workflow components initialized successfully")
            
        except Exception as e:
            logger.warning(f"Failed to initialize workflow components: {e}")
    
    def register_agent(self, agent: OpenAIAgent) -> None:
        """Register an agent with the orchestrator."""
        self.agents[agent.name] = agent
        logger.info(f"Registered agent: {agent.name} ({agent.role.value})")
        
        # Update workflow planner with agent tools
        if self.workflow_planner:
            agent_tools = agent._get_available_tools()
            current_tools = self.workflow_planner.available_tools or []
            self.workflow_planner.update_available_tools(current_tools + agent_tools)
    
    async def _execute_agent_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool through the appropriate agent."""
        
        # Find agent that can handle this tool
        for agent_name, agent in self.agents.items():
            for capability in agent.capabilities:
                if tool_name in capability.tools:
                    logger.debug(f"Executing {tool_name} through agent {agent_name}")
                    return await agent.tool_executor.execute_tool(tool_name, parameters)
        
        # Fallback to direct tool executor
        return await self.tool_executor.execute_tool(tool_name, parameters)
    
    async def process_complex_request(
        self,
        request: str,
        context: Optional[AgentContext] = None
    ) -> Dict[str, Any]:
        """Process a complex request that may require multiple agents and workflows."""
        
        if not self.agents:
            return {
                "success": False,
                "error": "No agents registered with orchestrator"
            }
        
        # Create context if not provided
        if context is None:
            context = AgentContext(session_id=str(uuid.uuid4()))
        
        try:
            # Determine if this requires workflow planning
            if self.workflow_planner and len(self.agents) > 1:
                # Create workflow plan
                workflow_plan = self.workflow_planner.create_workflow_plan(request, {
                    "available_agents": list(self.agents.keys()),
                    "context": context.shared_memory
                })
                
                # Execute workflow if planner created one
                if workflow_plan and len(workflow_plan.steps) > 1:
                    logger.info(f"Executing workflow with {len(workflow_plan.steps)} steps")
                    
                    workflow_result = await self.workflow_executor.execute_workflow(
                        workflow_plan,
                        context.shared_memory
                    )
                    
                    return {
                        "success": workflow_result.success,
                        "response": f"Completed workflow with {len(workflow_result.steps_completed)} steps",
                        "workflow_result": workflow_result,
                        "context": context
                    }
            
            # Fallback to single agent processing
            # Choose the most appropriate agent (for now, use the first orchestrator or any agent)
            selected_agent = None
            for agent in self.agents.values():
                if agent.role == AgentRole.ORCHESTRATOR:
                    selected_agent = agent
                    break
            
            if not selected_agent:
                selected_agent = next(iter(self.agents.values()))
            
            logger.info(f"Processing request with agent: {selected_agent.name}")
            return await selected_agent.process_request(request, context)
            
        except Exception as e:
            logger.error(f"Complex request processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "context": context
            }
    
    def get_orchestrator_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        agent_stats = {}
        for name, agent in self.agents.items():
            agent_stats[name] = agent.get_performance_stats()
        
        return {
            "registered_agents": len(self.agents),
            "agent_roles": {name: agent.role.value for name, agent in self.agents.items()},
            "workflow_planner_available": self.workflow_planner is not None,
            "workflow_executor_available": self.workflow_executor is not None,
            "agent_statistics": agent_stats
        }