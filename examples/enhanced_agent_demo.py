"""Demo script for the Enhanced LLM Agent with MCP integration."""

import asyncio
import logging
from src.agent import EnhancedLLMAgent

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def demo_enhanced_agent():
    """Demonstrate the enhanced agent capabilities."""
    print("🚀 Enhanced LLM Agent Demo")
    print("=" * 50)
    
    # Create enhanced agent
    agent = EnhancedLLMAgent(
        llm_provider="openai",  # or any other provider
        enable_mcp=True
    )
    
    print("📊 Agent Status:")
    mcp_status = agent.get_mcp_status()
    print(f"MCP Enabled: {mcp_status.get('enabled', False)}")
    print(f"MCP Status: {mcp_status.get('status', 'unknown')}")
    
    # Get tool information
    print("\n🔧 Available Tools:")
    tools_info = agent.get_available_tools_info()
    print(f"Total Tools: {tools_info.get('total_tools', 0)}")
    print(f"Built-in Tools: {tools_info.get('builtin_tools', 0)}")
    print(f"MCP Tools: {tools_info.get('mcp_tools', 0)}")
    
    # Show tool categories
    print("\n📂 Tool Categories:")
    categories = agent.get_tool_categories()
    for category, tools in categories.items():
        if tools:
            print(f"  {category.title()}: {', '.join(tools)}")
    
    # Example query processing
    print("\n💬 Processing Example Query...")
    query = "Search for information about Python asyncio and then analyze the results"
    
    try:
        response = await agent.process_query_async(query, max_iterations=3)
        
        print(f"\n✅ Query processed successfully!")
        print(f"Response: {response.content[:200]}...")
        print(f"Tool calls made: {len(response.tool_calls_made)}")
        print(f"MCP tools used: {response.mcp_tools_used}")
        print(f"Workflow steps: {len(response.workflow_steps)}")
        
        # Show execution statistics
        if response.execution_stats:
            print(f"\n📈 Execution Statistics:")
            for key, value in response.execution_stats.items():
                print(f"  {key}: {value}")
    
    except Exception as e:
        print(f"❌ Error processing query: {e}")
    
    # Demonstrate tool search
    print("\n🔍 Tool Search Demo:")
    search_results = agent.search_tools("search")
    print(f"Found {len(search_results)} tools matching 'search':")
    for tool in search_results[:3]:  # Show first 3
        print(f"  - {tool.name} ({tool.tool_type}): {tool.description[:50]}...")
    
    # Get recommended tools
    print("\n💡 Tool Recommendations:")
    recommendations = agent.get_recommended_tools("I need to analyze some data from a website")
    print(f"Recommended tools for data analysis task:")
    for tool in recommendations[:3]:  # Show first 3
        print(f"  - {tool.name} ({tool.tool_type}): {tool.description[:50]}...")
    
    # Cleanup
    await agent.shutdown()
    print("\n🏁 Demo completed!")


def demo_sync_fallback():
    """Demonstrate synchronous fallback when async is not available."""
    print("\n🔄 Synchronous Fallback Demo")
    print("=" * 40)
    
    agent = EnhancedLLMAgent(enable_mcp=False)  # Disable MCP for sync demo
    
    query = "What is 2 + 2?"
    response = agent.process_query(query)
    
    print(f"Response: {response.content}")
    print(f"Success: {response.success}")
    print(f"Tool calls: {len(response.tool_calls_made)}")


if __name__ == "__main__":
    print("Enhanced LLM Agent Demo")
    print("This demo shows the capabilities of the enhanced agent with MCP integration.")
    print("\nNote: This demo requires proper LLM provider configuration.")
    print("Make sure you have the necessary API keys configured.\n")
    
    # Run async demo
    try:
        asyncio.run(demo_enhanced_agent())
    except Exception as e:
        print(f"Async demo failed: {e}")
        print("Falling back to synchronous demo...")
        demo_sync_fallback()