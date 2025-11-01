"""Core agent orchestration logic."""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from ..llm.factory import LLMFactory
from ..llm.base import Message, ToolCall
from ..tools.web_search import web_search
from ..tools.python_executor import execute_python_code
from ..tools.browser_automation import navigate_to, get_page_content, find_and_extract, click_element, fill_form

@dataclass
class AgentResponse:
    """Response from the agent."""
    content: str
    tool_calls_made: List[Dict[str, Any]]
    success: bool
    error: Optional[str] = None

class LLMAgent:
    """Main LLM-powered agent that orchestrates tools."""
    
    def __init__(self, llm_provider: str = None):
        self.llm = LLMFactory.create_llm(llm_provider)
        self.conversation_history: List[Message] = []
        self.tool_calls_made: List[Dict[str, Any]] = []
        
        # Define available tools
        self.tools = self._define_tools()
        
        # System prompt
        self.system_prompt = self._create_system_prompt()
    
    def _define_tools(self) -> List[Dict[str, Any]]:
        """Define the available tools for the LLM."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search the web for information using DuckDuckGo",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query"
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "Maximum number of results to return (default: 5)",
                                "default": 5
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_python_code",
                    "description": "Execute Python code safely and return the results",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "code": {
                                "type": "string",
                                "description": "The Python code to execute"
                            },
                            "timeout": {
                                "type": "integer",
                                "description": "Timeout in seconds (default: 30)",
                                "default": 30
                            }
                        },
                        "required": ["code"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "navigate_to",
                    "description": "Navigate to a web page",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "The URL to navigate to"
                            }
                        },
                        "required": ["url"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_page_content",
                    "description": "Get the content of the current web page",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "find_and_extract",
                    "description": "Find elements on the current page and extract their text or attributes",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "selector": {
                                "type": "string",
                                "description": "CSS selector to find elements"
                            },
                            "attribute": {
                                "type": "string",
                                "description": "Attribute to extract (optional, defaults to text content)"
                            }
                        },
                        "required": ["selector"]
                    }
                }
            }
        ]
    
    def _create_system_prompt(self) -> str:
        """Create the system prompt for the agent."""
        return """You are an intelligent AI agent with access to powerful tools. Your role is to help users by:

1. Understanding their requests
2. Using the appropriate tools to gather information or perform tasks
3. Synthesizing the results to provide comprehensive answers

Available tools:
- web_search: Search the web for information
- execute_python_code: Run Python code for calculations, data analysis, etc.
- navigate_to: Go to web pages
- get_page_content: Get content from web pages
- find_and_extract: Extract specific elements from web pages

Guidelines:
- Always think step by step
- Use tools when needed to gather information
- Provide clear, helpful responses
- If a tool fails, try alternative approaches
- Be thorough but concise in your explanations

When you need to use tools, call them with the appropriate parameters. Always explain what you're doing and why."""
    
    def _execute_tool(self, tool_call: ToolCall) -> Dict[str, Any]:
        """Execute a tool call and return the result."""
        tool_name = tool_call.name
        args = tool_call.arguments
        
        try:
            if tool_name == "web_search":
                result = web_search(
                    query=args.get("query", ""),
                    max_results=args.get("max_results", 5)
                )
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            
            elif tool_name == "execute_python_code":
                result = execute_python_code(
                    code=args.get("code", ""),
                    timeout=args.get("timeout", 30)
                )
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            
            elif tool_name == "navigate_to":
                result = navigate_to(url=args.get("url", ""))
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            
            elif tool_name == "get_page_content":
                result = get_page_content()
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            
            elif tool_name == "find_and_extract":
                result = find_and_extract(
                    selector=args.get("selector", ""),
                    attribute=args.get("attribute")
                )
                return {
                    "success": True,
                    "result": result,
                    "tool": tool_name
                }
            
            else:
                return {
                    "success": False,
                    "error": f"Unknown tool: {tool_name}",
                    "tool": tool_name
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name
            }
    
    def process_query(self, query: str, max_iterations: int = 5) -> AgentResponse:
        """Process a user query using the agent."""
        print(f"🤖 Processing query: {query}")
        
        # Add user message to conversation
        user_message = Message(role="user", content=query)
        self.conversation_history.append(user_message)
        
        # Create messages for LLM (system + conversation)
        messages = [Message(role="system", content=self.system_prompt)]
        messages.extend(self.conversation_history)
        
        tool_calls_made = []
        
        try:
            for iteration in range(max_iterations):
                print(f"🔄 Iteration {iteration + 1}/{max_iterations}")
                
                # Get response from LLM
                response = self.llm.generate_response(messages, tools=self.tools)
                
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
                
                # Execute tool calls
                for tool_call in response.tool_calls:
                    print(f"🔧 Executing tool: {tool_call.name}")
                    tool_result = self._execute_tool(tool_call)
                    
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
            
            return AgentResponse(
                content=final_response.content,
                tool_calls_made=tool_calls_made,
                success=True
            )
        
        except Exception as e:
            return AgentResponse(
                content=f"Error processing query: {str(e)}",
                tool_calls_made=tool_calls_made,
                success=False,
                error=str(e)
            )
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history.clear()
        self.tool_calls_made.clear()
    
    def get_history(self) -> List[Message]:
        """Get conversation history."""
        return self.conversation_history.copy()


