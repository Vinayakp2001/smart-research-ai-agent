"""Google Gemini LLM provider implementation."""

import json
from typing import List, Dict, Any, Optional
import google.generativeai as genai

from .base import BaseLLM, LLMResponse, Message, ToolCall

class GoogleProvider(BaseLLM):
    """Google Gemini LLM provider using the Gemini API."""
    
    def __init__(self, api_key: str, model: str = "gemini-pro"):
        super().__init__(api_key, model)
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel(model)
    
    def generate_response(
        self, 
        messages: List[Message], 
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.1
    ) -> LLMResponse:
        """Generate a response using Google's Gemini API."""
        
        # Convert our Message format to Gemini format
        gemini_messages = []
        for msg in messages:
            if msg.role == "system":
                # Gemini handles system messages differently
                continue
            
            role = "user" if msg.role == "user" else "model"
            gemini_messages.append({
                "role": role,
                "parts": [{"text": msg.content}]
            })
        
        # Prepare generation config
        generation_config = {
            "temperature": temperature,
        }
        
        try:
            # Create chat session
            chat = self.client.start_chat(history=gemini_messages[:-1] if gemini_messages else [])
            
            # Get the latest message
            latest_message = messages[-1].content if messages else ""
            
            # Add tool information to the prompt if tools are available
            if tools:
                tool_descriptions = []
                for tool in tools:
                    if "function" in tool:
                        func = tool["function"]
                        tool_descriptions.append(f"- {func['name']}: {func['description']}")
                
                if tool_descriptions:
                    tool_prompt = f"\n\nAvailable tools:\n" + "\n".join(tool_descriptions)
                    tool_prompt += "\n\nIf you need to use a tool, respond with: TOOL_CALL: tool_name(arguments)"
                    latest_message += tool_prompt
            
            # Generate response
            response = chat.send_message(
                latest_message,
                generation_config=generation_config
            )
            
            # Parse tool calls from response
            tool_calls = []
            content = response.text
            
            # Look for tool call patterns in the response
            if "TOOL_CALL:" in content:
                lines = content.split('\n')
                for line in lines:
                    if line.strip().startswith("TOOL_CALL:"):
                        tool_part = line.strip().replace("TOOL_CALL:", "").strip()
                        if "(" in tool_part and ")" in tool_part:
                            tool_name = tool_part.split("(")[0].strip()
                            args_part = tool_part.split("(")[1].split(")")[0].strip()
                            
                            # Simple argument parsing
                            args = {}
                            if args_part:
                                # This is a simplified parser - in practice you'd want more robust parsing
                                if "query" in args_part:
                                    query_start = args_part.find("query=") + 6
                                    query_end = args_part.find(",", query_start)
                                    if query_end == -1:
                                        query_end = len(args_part)
                                    args["query"] = args_part[query_start:query_end].strip('"\'')
                            
                            tool_calls.append(ToolCall(
                                name=tool_name,
                                arguments=args
                            ))
            
            return LLMResponse(
                content=content,
                tool_calls=tool_calls,
                finish_reason="stop",
                usage={
                    "prompt_tokens": 0,  # Gemini doesn't provide token counts in the same way
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            )
            
        except Exception as e:
            raise Exception(f"Google Gemini API error: {str(e)}")
    
    def create_tool_definition(self, name: str, description: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Create a tool definition in Gemini format."""
        # Placeholder for future Gemini function calling implementation
        return {
            "name": name,
            "description": description,
            "parameters": parameters
        }
