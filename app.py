"""Streamlit web interface for the LLM Agent."""

import streamlit as st
import json
from datetime import datetime
from src.agent.core import LLMAgent

# Page config
st.set_page_config(
    page_title="LLM Agent",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if "agent" not in st.session_state:
    st.session_state.agent = None
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []
if "tool_calls_history" not in st.session_state:
    st.session_state.tool_calls_history = []

def initialize_agent():
    """Initialize the agent with selected provider."""
    provider = st.session_state.get("llm_provider", "google")
    if st.session_state.agent is None or st.session_state.agent.llm.model != provider:
        st.session_state.agent = LLMAgent(llm_provider=provider)
        st.session_state.conversation_history = []
        st.session_state.tool_calls_history = []

def main():
    """Main Streamlit app."""
    
    # Header
    st.title("🤖 LLM-Powered Agent")
    st.markdown("An intelligent agent that can search the web, execute Python code, and browse websites.")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # LLM Provider selection
        llm_provider = st.selectbox(
            "LLM Provider",
            ["google", "mock", "ollama", "openai"],
            index=0,
            help="Choose the LLM provider. Google Gemini is recommended for best results."
        )
        
        if llm_provider != st.session_state.get("llm_provider"):
            st.session_state.llm_provider = llm_provider
            initialize_agent()
        
        # Provider info
        if llm_provider == "mock":
            st.info("🔧 Mock provider - No API key needed, limited functionality")
        elif llm_provider == "ollama":
            st.info("🆓 Ollama - Free local LLM, requires Ollama installation")
        elif llm_provider == "openai":
            st.warning("💰 OpenAI - Requires API key, has costs")
        elif llm_provider == "google":
            st.info("🆓 Google Gemini - Free tier available")
        
        st.divider()
        
        # Clear conversation button
        if st.button("🗑️ Clear Conversation", type="secondary"):
            st.session_state.conversation_history = []
            st.session_state.tool_calls_history = []
            if st.session_state.agent:
                st.session_state.agent.clear_history()
            st.rerun()
        
        # Show conversation stats
        st.metric("Messages", len(st.session_state.conversation_history))
        st.metric("Tool Calls", len(st.session_state.tool_calls_history))
    
    # Main chat interface
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Chat messages
        st.header("💬 Conversation")
        
        # Display conversation history
        for i, message in enumerate(st.session_state.conversation_history):
            if message["role"] == "user":
                with st.chat_message("user"):
                    st.write(message["content"])
            elif message["role"] == "assistant":
                with st.chat_message("assistant"):
                    st.write(message["content"])
            elif message["role"] == "tool":
                with st.chat_message("assistant"):
                    st.write(f"🔧 Tool result: {message['content'][:200]}...")
    
    with col2:
        # Tool calls history
        st.header("🔧 Tool Calls")
        
        if st.session_state.tool_calls_history:
            for i, tool_call in enumerate(st.session_state.tool_calls_history):
                with st.expander(f"Tool {i+1}: {tool_call['tool']}"):
                    st.json(tool_call)
        else:
            st.info("No tool calls yet")
    
    # Input area
    st.divider()
    
    # Chat input
    user_input = st.chat_input("Ask me anything! Try: 'Search for latest Python news' or 'Calculate 5!'")
    
    if user_input:
        # Add user message to history
        st.session_state.conversation_history.append({
            "role": "user",
            "content": user_input,
            "timestamp": datetime.now().isoformat()
        })
        
        # Initialize agent if needed
        if st.session_state.agent is None:
            initialize_agent()
        
        # Process the query
        with st.spinner("🤖 Agent is thinking..."):
            try:
                response = st.session_state.agent.process_query(user_input)
                
                # Add assistant response to history
                st.session_state.conversation_history.append({
                    "role": "assistant",
                    "content": response.content,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Add tool calls to history
                for tool_call in response.tool_calls_made:
                    st.session_state.tool_calls_history.append(tool_call)
                
                # Show success/error
                if response.success:
                    st.success("✅ Query processed successfully!")
                else:
                    st.error(f"❌ Error: {response.error}")
                
            except Exception as e:
                st.error(f"❌ Unexpected error: {str(e)}")
                st.session_state.conversation_history.append({
                    "role": "assistant",
                    "content": f"Sorry, I encountered an error: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
        
        # Rerun to show new messages
        st.rerun()

if __name__ == "__main__":
    main()
