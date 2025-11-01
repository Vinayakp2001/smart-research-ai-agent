"""OpenAI LLM provider implementation."""

import json
from typing import List, Dict, Any, Optional
from openai import OpenAI

from .base import BaseLLM, LLMResponse, Message, ToolCall

class OpenAIProvider(BaseLLM):
    """OpenAI LLM provider using the OpenAI API."""
    
    def __init__(self, api_key: str, model: str = "gpt-4-turbo-preview"):
        super().__init__(api_key, model)
        self.client = OpenAI(api_key=api_key)
    
    def generate_response(
        self, 
        messages: List[Message], 
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1
    ) -> LLMResponse:
        """Generate a response using OpenAI's API."""
        
        # Convert our Message format to OpenAI format
        openai_messages = []
        for msg in messages:
            openai_msg = {
                "role": msg.role,
                "content": msg.content
            }
            
            # Handle tool calls in assistant messages
            if msg.tool_calls:
                openai_msg["tool_calls"] = []
                for tc in msg.tool_calls:
                    openai_msg["tool_calls"].append({
                        "id": tc.id or f"call_{len(openai_msg['tool_calls'])}",
                        "type": "function",
                        "function": {
                            "name": tc.name,
                            "arguments": json.dumps(tc.arguments)
                        }
                    })
            
            # Handle tool result messages
            if msg.tool_call_id:
                openai_msg["tool_call_id"] = msg.tool_call_id
            
            openai_messages.append(openai_msg)
        
        # Prepare the API call
        kwargs = {
            "model": self.model,
            "messages": openai_messages,
            "temperature": temperature,
        }
        
        # Add tools if provided
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        
        try:
            response = self.client.chat.completions.create(**kwargs)
            
            # Extract the response
            choice = response.choices[0]
            message = choice.message
            
            # Parse tool calls if any
            tool_calls = []
            if message.tool_calls:
                for tc in message.tool_calls:
                    tool_calls.append(ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=json.loads(tc.function.arguments)
                    ))
            
            return LLMResponse(
                content=message.content or "",
                tool_calls=tool_calls,
                finish_reason=choice.finish_reason,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            )
            
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
    
    def create_tool_definition(self, name: str, description: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create a tool definition in OpenAI format."""
        return {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }


