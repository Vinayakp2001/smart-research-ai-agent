"""Mock LLM provider for testing without external APIs."""

from typing import List, Dict, Any, Optional
from .base import BaseLLM, LLMResponse, Message, ToolCall

class MockProvider(BaseLLM):
    """Mock LLM provider for testing."""
    
    def __init__(self, api_key: str = "", model: str = "mock-model"):
        super().__init__(api_key, model)
    
    def generate_response(
        self,
        messages: List[Message],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1
    ) -> LLMResponse:
        """Generate a mock response."""
        
        # Check if we have tool results in the conversation (meaning tools were already called)
        has_tool_results = any(msg.role == "tool" for msg in messages)
        
        # Get the latest user message
        user_message = None
        for msg in reversed(messages):
            if msg.role == "user":
                user_message = msg.content
                break
        
        if not user_message:
            user_message = "Hello"
        
        # If we already have tool results, provide a final answer
        if has_tool_results:
            if "factorial" in user_message.lower():
                return LLMResponse(
                    content="I've calculated the factorial of 5 for you. The result is 120. This was computed using a recursive Python function.",
                    tool_calls=[],
                    finish_reason="stop",
                    usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                )
            elif any(keyword in user_message.lower() for keyword in ["search", "find", "look up", "latest version"]):
                return LLMResponse(
                    content="I've searched for the latest Python version information. Based on the search results, I can provide you with the most current information about Python releases.",
                    tool_calls=[],
                    finish_reason="stop",
                    usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                )
            else:
                return LLMResponse(
                    content="I've completed the requested task using the appropriate tools. The results show the information you were looking for.",
                    tool_calls=[],
                    finish_reason="stop",
                    usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                )
        
        # Simple pattern matching for tool calls (only if no tool results yet)
        tool_calls = []
        
        # Check if the message suggests using tools
        if any(keyword in user_message.lower() for keyword in ["search", "find", "look up", "latest version"]):
            tool_calls.append(ToolCall(
                name="web_search",
                arguments={"query": user_message, "max_results": 5}
            ))
        
        elif any(keyword in user_message.lower() for keyword in ["calculate", "python", "code", "factorial", "math"]):
            if "factorial" in user_message.lower():
                code = """
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n-1)

result = factorial(5)
print(f"Factorial of 5 is: {result}")
result
"""
            else:
                code = "result = 2 + 2\nprint(f'2 + 2 = {result}')\nresult"
            
            tool_calls.append(ToolCall(
                name="execute_python_code",
                arguments={"code": code}
            ))
        
        # Generate response content
        if tool_calls:
            content = f"I'll help you with that. Let me use the appropriate tool to get the information you need."
        else:
            # Provide more intelligent responses for general questions
            if "tell me about yourself" in user_message.lower() or "who are you" in user_message.lower():
                content = "I'm an AI agent with access to powerful tools! I can search the web, execute Python code, browse websites, and help you solve problems. I'm designed to be helpful and can use different tools based on what you need."
            elif "what tools" in user_message.lower() or "what can you do" in user_message.lower():
                content = "I have several powerful tools at my disposal:\n\n🔍 **Web Search** - I can search the internet for real-time information using DuckDuckGo\n🐍 **Python Executor** - I can write and run Python code for calculations, data analysis, and more\n🌐 **Browser Automation** - I can visit websites, extract content, and interact with web pages\n\nJust ask me to search for something, calculate something, or browse a website!"
            elif "hindi" in user_message.lower():
                content = "Yes, I can understand and respond in Hindi! मैं हिंदी में भी बात कर सकता हूं। आप मुझसे हिंदी में भी सवाल पूछ सकते हैं।"
            else:
                content = f"I understand you're asking: '{user_message}'. I'm an AI agent that can help you with web searches, Python calculations, and web browsing. Try asking me to search for something, calculate something, or visit a website!"
        
        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason="stop",
            usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        )
    
    def create_tool_definition(self, name: str, description: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create a tool definition."""
        return {
            "name": name,
            "description": description,
            "parameters": parameters
        }
