# 📁 Project Structure

## Clean, Professional Organization

```
enhanced-llm-agent/
├── 📂 src/                          # Core source code
│   ├── agent/                       # Agent orchestration & patterns
│   │   ├── core.py                  # Main agent logic
│   │   ├── enhanced.py              # OpenAI patterns integration
│   │   ├── conversation.py          # Context management
│   │   ├── compatibility.py         # Cross-provider compatibility
│   │   └── openai_patterns.py       # OpenAI agent patterns
│   │
│   ├── llm/                         # LLM provider abstractions
│   │   ├── base.py                  # Common interface
│   │   ├── factory.py               # Provider factory
│   │   ├── google_provider.py       # Google Gemini
│   │   ├── openai_provider.py       # OpenAI GPT
│   │   ├── ollama_provider.py       # Ollama (local)
│   │   └── ollama_gpu_provider.py   # GPU-enhanced Ollama
│   │
│   ├── tools/                       # Tool implementations
│   │   ├── web_search.py            # DuckDuckGo search
│   │   ├── python_executor.py       # Code execution
│   │   ├── browser_automation.py    # Web scraping
│   │   └── gpu_browser_automation.py # GPU-enhanced scraping
│   │
│   ├── workflow/                    # Complex workflows
│   │   ├── executor.py              # Workflow execution
│   │   ├── planner.py               # Workflow planning
│   │   └── models.py                # Workflow data models
│   │
│   ├── mcp/                         # Model Context Protocol
│   │   ├── manager.py               # MCP management
│   │   ├── executor.py              # MCP execution
│   │   ├── integration.py           # MCP integration
│   │   └── models.py                # MCP data models
│   │
│   └── config/                      # Configuration management
│       ├── manager.py               # Config manager
│       └── integration.py           # Config integration
│
├── 📂 examples/                     # Workflow demonstrations
│   ├── search_analysis_workflow.py  # Search & analysis
│   ├── browser_automation_workflow.py # Web scraping
│   ├── multi_step_research_workflow.py # Research workflows
│   └── enhanced_agent_demo.py       # Agent demonstrations
│
├── 📂 styles/                       # UI styling
│   ├── main.css                     # Main stylesheet
│   ├── themes.css                   # Theme definitions
│   ├── animations.css               # Animations
│   └── icons.css                    # Icon styles
│
├── 📂 utils/                        # Utility functions
│   └── style_loader.py              # CSS loader for Streamlit
│
├── 📂 .kiro/                        # Kiro IDE configuration
│   ├── specs/                       # Feature specifications
│   └── settings/                    # IDE settings
│
├── 📄 app_enhanced.py               # Main Streamlit application
├── 📄 demo_agent.py                 # CLI demo interface
├── 📄 requirements.txt              # Python dependencies
├── 📄 setup.py                      # Package setup
├── 📄 .env.example                  # Environment template
├── 📄 .gitignore                    # Git ignore rules
├── 📄 README.md                     # Project documentation
└── 📄 LICENSE                       # License file

## 🚫 Not Included (Ignored by Git)

- `.env` - Your actual API keys (never commit!)
- `agent_env/` - Virtual environment
- `__pycache__/` - Python cache files
- `.vscode/` - IDE settings
- `test_*.py` - Test files (development only)
- `*_backup.py` - Backup files
- `*_working.py` - Development versions

## 📝 Key Files

### Entry Points
- **app_enhanced.py** - Main web interface (Streamlit)
- **demo_agent.py** - Command-line interface

### Configuration
- **.env.example** - Template for environment variables
- **src/config.py** - Configuration management

### Core Logic
- **src/agent/core.py** - Main agent orchestration
- **src/llm/factory.py** - LLM provider factory
- **src/tools/** - Tool implementations

## 🎯 Clean Structure Benefits

✅ **Organized** - Clear separation of concerns
✅ **Professional** - No clutter or duplicate files
✅ **Maintainable** - Easy to navigate and understand
✅ **Secure** - No sensitive data in repository
✅ **Scalable** - Easy to add new features

## 🔧 Development Workflow

1. **Main app**: `streamlit run app_enhanced.py`
2. **CLI demo**: `python demo_agent.py`
3. **Add features**: Follow the src/ structure
4. **Examples**: Add to examples/ directory
5. **Tests**: Keep in local tests/ folder (not committed)
