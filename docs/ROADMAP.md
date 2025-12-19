# Project Roadmap

## Current Status
Multi-provider LLM agent framework with web search, code execution, and browser automation capabilities.

## Planned Features

### 🚀 Phase 1: OpenAI Agents Integration
**Goal**: Integrate OpenAI Agents Python patterns for better orchestration

**Features**:
- OpenAI Agents pattern integration while maintaining multi-provider support
- Enhanced conversation context and tool calling capabilities
- Preserve existing Streamlit and CLI interfaces
- Graceful fallback when OpenAI API is unavailable

### 🔧 Phase 2: Model Context Protocol (MCP)
**Goal**: Add extensible tool integration through MCP

**Features**:
- Automatic discovery and registration of MCP tools
- Handle requests through appropriate MCP servers
- Fallback to built-in tools when MCP unavailable
- Hot-reload MCP configuration without restart

### 🎯 Phase 3: Enhanced Tool Orchestration
**Goal**: Intelligent multi-step workflow execution

**Features**:
- Plan and execute complex multi-step workflows
- Chain tools with output-to-input passing
- Alternative approaches on tool failure
- Comprehensive workflow summaries

### 📚 Phase 4: Example Workflows
**Goal**: Comprehensive demonstrations of capabilities

**Features**:
- 5+ example workflows showcasing different capabilities
- Search, analysis, browser automation, and MCP integration demos
- Clear step-by-step explanations
- Helpful debugging information on failures

### 🔄 Phase 5: Advanced Features
**Goal**: Production-ready enhancements

**Features**:
- Performance optimization
- Advanced error handling and recovery
- Monitoring and analytics
- Plugin architecture for custom tools

## Implementation Notes

### Backward Compatibility
- All existing API endpoints remain functional
- Existing tool calls work exactly as before
- Sensible defaults for missing configuration
- Legacy mode when new features disabled

### Technical Considerations
- Maintain multi-provider architecture
- Ensure graceful degradation
- Keep configuration simple
- Preserve existing user workflows

## Contributing
See `docs/CONTRIBUTING.md` for development guidelines and how to contribute to these roadmap items.