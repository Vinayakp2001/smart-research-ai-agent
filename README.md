# Enhanced LLM Agent with Deep Search

A powerful multi-provider LLM agent framework with advanced Deep Search capabilities, conversational context, and intelligent content discovery.

## 🌟 Features

### Core Capabilities
- **Multi-Provider LLM Support**: OpenAI GPT, Google Gemini, Anthropic Claude, Ollama (local)
- **Deep Search & Analysis**: Intelligent URL-based research with context-aware results
- **Conversational Context**: Maintains conversation history and follow-up question handling
- **Advanced Workflows**: Search Analysis, Browser Automation, Multi-Step Research
- **Real-time Content Discovery**: JavaScript rendering, app discovery, dynamic content extraction

### Deep Search Features
- **URL Detection**: Automatically detects URLs in chat and triggers deep analysis
- **Multi-Strategy Content Extraction**: HTTP requests, Selenium rendering, manual injection
- **App Discovery**: Finds and analyzes individual applications/services on platforms
- **Intent Recognition**: Understands user research goals (SEO, cryptocurrency, financial, etc.)
- **Follow-up Questions**: Maintains context for natural conversation flow
- **Real-time Progress**: Live updates during analysis with detailed logging

### User Interfaces
- **Streamlit Web Interface**: Interactive chat with advanced workflow execution
- **Professional Design**: Clean, emoji-free interface with CSS styling
- **Tabbed Navigation**: Chat, Workflows, Results, Settings
- **Real-time Analytics**: Workflow execution history and performance metrics

## 🚀 Quick Start

### Prerequisites
```bash
pip install streamlit google-generativeai openai anthropic
pip install requests beautifulsoup4 selenium plotly pandas numpy
pip install duckduckgo-search jupyter-client ipykernel
```

### Basic Usage
```bash
# Run the enhanced Streamlit interface
streamlit run app_enhanced.py

# Or run the basic demo
python demo_agent.py
```

### Environment Setup
Create a `.env` file:
```env
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
DEFAULT_LLM_PROVIDER=google
```

## 💬 Chat Usage Examples

### Deep Search
```
"https://stormmcp.ai/apps find me MCP servers related to cryptocurrency"
```

### Follow-up Questions
```
User: "https://example.com/products analyze this for competitors"
Assistant: [Provides analysis]
User: "Tell me more about the pricing comparison"
Assistant: [References previous analysis with additional details]
```

### Regular Chat
```
"What are the latest trends in AI?"
"Calculate 15% of 2500"
"Search for Python best practices"
```

## 🏗️ Architecture

### Core Components
- `app_enhanced.py` - Main Streamlit interface with full functionality
- `src/agent/core.py` - Agent orchestration and conversation management
- `src/llm/` - Multi-provider LLM abstractions
- `src/tools/` - Tool implementations (search, Python execution, browser automation)

### Deep Search Pipeline
1. **URL Detection** - Automatic URL recognition in chat
2. **Content Extraction** - Multi-strategy content discovery
3. **App Discovery** - Platform-specific application detection
4. **Intent Analysis** - Understanding user research goals
5. **Targeted Research** - Context-aware additional research
6. **Synthesis** - LLM-powered comprehensive analysis

### Conversation Management
- **Context History** - Maintains last 10 conversation exchanges
- **Session Data** - Tracks current analysis results
- **Follow-up Detection** - Recognizes continuation questions
- **Smart Context** - Builds context-aware prompts

## 🔧 Configuration

### LLM Providers
- **Google Gemini** (default) - Fast and efficient
- **OpenAI GPT** - High quality responses
- **Anthropic Claude** - Advanced reasoning
- **Ollama** - Local deployment option

### Deep Search Settings
- **Context Limit** - Number of conversation exchanges to remember
- **Research Depth** - Basic, detailed, or comprehensive analysis
- **Content Extraction** - Multiple fallback strategies
- **App Discovery** - Platform-specific detection rules

## 📊 Advanced Features

### Workflow Execution
- **Real-time Progress** - Live status updates and progress bars
- **Execution Logs** - Detailed step-by-step logging
- **Result Analytics** - Performance metrics and success rates
- **Export Options** - Save results in multiple formats

### Professional UI
- **Clean Design** - Professional appearance without emoji clutter
- **Responsive Layout** - Works on desktop and mobile
- **Status Indicators** - Clear visual feedback
- **Error Handling** - Graceful degradation and helpful messages

## 🛠️ Development

### Project Structure
```
├── app_enhanced.py          # Main Streamlit application
├── src/
│   ├── agent/              # Core agent logic
│   ├── llm/                # LLM provider implementations
│   ├── tools/              # Tool implementations
│   └── config.py           # Configuration management
├── styles/                 # CSS styling files
├── utils/                  # Utility functions
└── examples/               # Workflow examples
```

### Adding New Features
1. **New LLM Provider** - Implement in `src/llm/`
2. **New Tool** - Add to `src/tools/`
3. **New Workflow** - Create in `examples/`
4. **UI Enhancement** - Modify `app_enhanced.py`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with Streamlit for the web interface
- Powered by multiple LLM providers for flexibility
- Uses BeautifulSoup and Selenium for content extraction
- Inspired by modern AI agent architectures

## 🔗 Links

- [Documentation](docs/)
- [Examples](examples/)
- [Contributing Guidelines](CONTRIBUTING.md)
- [Issue Tracker](https://github.com/yourusername/enhanced-llm-agent/issues)