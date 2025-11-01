"""Interactive demo of the LLM Agent."""

from src.agent.core import LLMAgent

def main():
    """Run the interactive agent demo."""
    print("🤖 LLM Agent Demo")
    print("=" * 50)
    print("This agent can help you with:")
    print("• Web searches (using DuckDuckGo)")
    print("• Python calculations and data analysis")
    print("• Web browsing and content extraction")
    print("• General questions and problem solving")
    print("\nType 'quit' to exit, 'clear' to clear history")
    print("=" * 50)
    
    # Create agent with mock provider
    agent = LLMAgent(llm_provider="mock")
    
    while True:
        try:
            # Get user input
            user_input = input("\n👤 You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if user_input.lower() == 'clear':
                agent.clear_history()
                print("🧹 Conversation history cleared.")
                continue
            
            if not user_input:
                continue
            
            # Process the query
            print("\n🤖 Agent: Processing your request...")
            response = agent.process_query(user_input)
            
            # Display response
            if response.success:
                print(f"\n🤖 Agent: {response.content}")
                
                if response.tool_calls_made:
                    print(f"\n🔧 Tools used: {len(response.tool_calls_made)}")
                    for i, tool_call in enumerate(response.tool_calls_made, 1):
                        print(f"  {i}. {tool_call['tool']}")
            else:
                print(f"\n❌ Error: {response.error}")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Unexpected error: {str(e)}")

if __name__ == "__main__":
    main()


