# LLM Agent Project Context

## Project Overview
This is a multi-provider LLM agent framework that combines search, code execution, and browser automation capabilities. The goal is to create a comprehensive example that demonstrates modern LLM-powered workflows.

## Key Components

### Core Architecture
- `src/agent/core.py` - Main agent orchestration and conversation management
- `src/llm/` - LLM provider abstractions supporting OpenAI, Google, Anthropic, Ollama
- `src/tools/` - Tool implementations for search, Python execution, browser automation
- `src/config.py` - Environment-based configuration management

### User Interfaces
- `app.py` - Streamlit web interface for interactive chat
- `demo_agent.py` - Command-line interface for testing

## Current Capabilities
- **Multi-provider LLM support**: OpenAI GPT, Google Gemini, Anthropic Claude, Ollama (local)
- **Web search**: DuckDuckGo, Google Custom Search, Serper API, Bing
- **Code execution**: Jupyter kernel integration for Python analysis
- **Browser automation**: Selenium and Playwright for web scraping
- **Conversation memory**: Maintains context across interactions

## Development Goals
1. Integrate OpenAI Agents Python patterns and best practices
2. Implement Model Context Protocol (MCP) for extensibility
3. Create comprehensive example workflows
4. Enhance the Streamlit interface with advanced features
5. Add structured agent orchestration patterns

## External Dependencies
- Multiple LLM provider SDKs (openai, google-generativeai, anthropic)
- Web automation tools (selenium, playwright)
- Search APIs (duckduckgo-search, google-api-python-client)
- Jupyter ecosystem (jupyter-client, ipykernel)

## Configuration Notes
- Uses .env file for API keys and configuration
- Supports running without API keys using mock or Ollama providers
- Configurable through environment variables
- Graceful degradation when services are unavailable