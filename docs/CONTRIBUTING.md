# Contributing Guidelines

## Code Quality Standards

### Python Code Style
- Follow PEP 8 conventions
- Use type hints for all function parameters and return values
- Maximum line length: 88 characters (Black formatter standard)
- Use docstrings for all classes and functions
- Prefer composition over inheritance

### Error Handling
- Use specific exception types rather than generic Exception
- Always log errors with appropriate context
- Implement graceful degradation for API failures
- Provide meaningful error messages to users

### Testing Standards
- Write unit tests for core functionality
- Mock external API calls in tests
- Aim for >80% code coverage on critical paths
- Use pytest for testing framework

## Architecture Principles

### LLM Provider Integration
- All LLM providers must implement the base LLMProvider interface
- Support graceful fallback between providers
- Implement proper rate limiting and retry logic
- Cache responses when appropriate

### Tool Integration
- Tools should be stateless and composable
- Each tool must have proper error handling
- Tools should validate inputs before execution
- Implement timeout mechanisms for long-running operations

### Security Guidelines
- Never log API keys or sensitive data
- Validate all user inputs before processing
- Use environment variables for configuration
- Implement proper session management

## Development Workflow

### Git Practices
- Use conventional commit messages
- Create feature branches for new functionality
- Require code review for main branch merges
- Keep commits atomic and focused

### Documentation
- Update README.md for any new features
- Document API changes in docstrings
- Maintain changelog for releases
- Include usage examples in documentation

## Getting Started

1. Clone the repository
2. Create a virtual environment: `python -m venv agent_env`
3. Activate it: `agent_env\Scripts\activate` (Windows) or `source agent_env/bin/activate` (Linux/Mac)
4. Install dependencies: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add your API keys
6. Run the app: `streamlit run app_enhanced.py`

## Project Structure

Follow the established structure in `PROJECT_STRUCTURE.md` when adding new features.