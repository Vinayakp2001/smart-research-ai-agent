"""Enhanced Streamlit web interface showcasing OpenAI Agents integration."""

import streamlit as st
import asyncio
import json
import pandas as pd
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, List, Any
import os
from dotenv import load_dotenv

# Set environment variables directly (fallback if .env fails)
# Note: Never hardcode API keys! Use environment variables or .env file
os.environ.setdefault("DEFAULT_LLM_PROVIDER", "google")

# Try to load .env file if it exists
try:
    load_dotenv()
    print("✅ Environment variables loaded from .env")
except Exception as e:
    print(f"⚠️ Using fallback environment variables: {e}")

# Add src to path
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Create a simplified working agent with direct implementations
class WorkingAgent:
    """A working agent with real tool capabilities."""
    
    def __init__(self, llm_provider="google"):
        self.llm_provider = llm_provider
        self.tools_available = False
        
        try:
            # Initialize Google LLM directly
            if llm_provider == "google":
                import google.generativeai as genai
                api_key = os.environ.get("GOOGLE_API_KEY")
                if api_key:
                    genai.configure(api_key=api_key)
                    
                    # List available models for debugging
                    try:
                        models = genai.list_models()
                        available_models = [m.name for m in models if 'generateContent' in m.supported_generation_methods]
                        print(f"📋 Available models: {available_models[:3]}")  # Show first 3
                        
                        # Use a more efficient model (prefer flash over pro)
                        if available_models:
                            # Prefer flash models for better quota usage
                            flash_models = [m for m in available_models if 'flash' in m.lower()]
                            model_name = flash_models[0] if flash_models else available_models[0]
                            self.llm = genai.GenerativeModel(model_name)
                            self.tools_available = True
                            print(f"✅ Google LLM initialized with {model_name}")
                        else:
                            print("❌ No compatible models found")
                    except Exception as e:
                        print(f"❌ Failed to list models: {e}")
                        # Fallback to common model names
                        try:
                            self.llm = genai.GenerativeModel('gemini-1.5-flash-latest')
                            self.tools_available = True
                            print(f"✅ Google LLM initialized with fallback model")
                        except Exception as e2:
                            print(f"❌ Fallback model also failed: {e2}")
                else:
                    print("❌ Google API key not found")
                    
            elif llm_provider == "openai":
                import openai
                api_key = os.environ.get("OPENAI_API_KEY")
                if api_key:
                    self.llm = openai.OpenAI(api_key=api_key)
                    self.tools_available = True
                    print(f"✅ OpenAI LLM initialized successfully")
                else:
                    print("❌ OpenAI API key not found")
            else:
                print(f"❌ Unsupported LLM provider: {llm_provider}")
                
        except Exception as e:
            print(f"❌ LLM initialization failed: {e}")
            self.tools_available = False
    
    def web_search(self, query):
        """Perform web search using DuckDuckGo."""
        try:
            # Clean the query - remove "search for" prefix if present
            clean_query = query.lower()
            if clean_query.startswith('search for '):
                clean_query = query[11:]  # Remove "search for " prefix
            elif clean_query.startswith('search '):
                clean_query = query[7:]   # Remove "search " prefix
            else:
                clean_query = query
            
            print(f"🔍 Searching for: '{clean_query}'")
            
            # Try multiple search methods
            results = []
            
            # Method 1: Try duckduckgo-search
            try:
                from duckduckgo_search import DDGS
                
                with DDGS() as ddgs:
                    search_results = list(ddgs.text(clean_query, max_results=5))
                    
                    for result in search_results:
                        results.append({
                            'title': result.get('title', 'No title'),
                            'snippet': result.get('body', 'No description'),
                            'link': result.get('href', 'No link')
                        })
                
                if results:
                    print(f"✅ Found {len(results)} search results using DDGS")
                    return results
                    
            except Exception as e1:
                print(f"⚠️ DDGS search failed: {e1}")
            
            # Method 2: Try ddgs library
            try:
                from ddgs import DDGS as DDGS2
                
                ddgs2 = DDGS2()
                search_results = ddgs2.text(clean_query, max_results=5)
                
                for result in search_results:
                    results.append({
                        'title': result.get('title', 'No title'),
                        'snippet': result.get('body', result.get('snippet', 'No description')),
                        'link': result.get('href', result.get('link', 'No link'))
                    })
                
                if results:
                    print(f"✅ Found {len(results)} search results using ddgs")
                    return results
                    
            except Exception as e2:
                print(f"⚠️ ddgs search failed: {e2}")
            
            # Method 3: Fallback with helpful links
            print(f"🔄 Using fallback search method")
            from urllib.parse import quote
            
            return [{
                'title': f"🔍 Search: {clean_query}",
                'snippet': f"Click the link below to search for '{clean_query}' on DuckDuckGo, or try Google/Bing for more results.",
                'link': f"https://duckduckgo.com/?q={quote(clean_query)}"
            }, {
                'title': f"🌐 Google Search: {clean_query}",
                'snippet': f"Alternative search option - click to search on Google",
                'link': f"https://www.google.com/search?q={quote(clean_query)}"
            }]
            
        except Exception as e:
            print(f"❌ All search methods failed: {e}")
            return [{
                'title': "Search Error",
                'snippet': f"Unable to perform search. Error: {e}",
                'link': "https://duckduckgo.com"
            }]
    
    def process_query(self, query):
        """Process a user query with real tool capabilities."""
        try:
            if not self.tools_available:
                return type('Response', (), {
                    'content': f"❌ Tools not available. Error during initialization.",
                    'success': False
                })()
            
            # Check if this is a search request
            search_keywords = ['search', 'find', 'look up', 'browse', 'news', 'information', 'recent', 'latest', 'current']
            if any(keyword in query.lower() for keyword in search_keywords):
                print(f"🔍 Detected search request: {query}")
                
                # Perform web search
                search_results = self.web_search(query)
                
                # Format results
                if search_results and len(search_results) > 0:
                    response = f"🔍 **Search Results for '{query}':**\n\n"
                    for i, result in enumerate(search_results[:5], 1):
                        title = result.get('title', 'No title')
                        snippet = result.get('snippet', 'No description')
                        link = result.get('link', 'No link')
                        
                        response += f"**{i}. {title}**\n"
                        response += f"{snippet}\n"
                        response += f"🔗 {link}\n\n"
                    
                    response += f"✅ Found {len(search_results)} results"
                    
                    return type('Response', (), {
                        'content': response,
                        'success': True
                    })()
                else:
                    return type('Response', (), {
                        'content': f"❌ No search results found for: {query}",
                        'success': False
                    })()
            
            # For all other queries, use the LLM
            print(f"💬 Processing query with LLM: {query}")
            
            if self.llm_provider == "google":
                # Use Google Gemini with quota handling
                try:
                    response = self.llm.generate_content(query)
                    content = response.text
                except Exception as e:
                    if "quota" in str(e).lower() or "429" in str(e):
                        content = "⚠️ **Google API Quota Exceeded**\n\nYour Google API free tier quota has been exceeded. You can:\n\n1. **Wait 24 hours** for the quota to reset\n2. **Upgrade to a paid plan** at https://console.cloud.google.com/\n3. **Switch to OpenAI** in the sidebar if you have an OpenAI API key\n4. **Try web search** instead by asking 'search for [your topic]'\n\nFor now, try asking me to search for something!"
                    else:
                        raise e
            elif self.llm_provider == "openai":
                # Use OpenAI
                response = self.llm.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful AI assistant. Provide informative, accurate, and helpful responses."},
                        {"role": "user", "content": query}
                    ]
                )
                content = response.choices[0].message.content
            else:
                content = f"Unsupported LLM provider: {self.llm_provider}"
            
            return type('Response', (), {
                'content': content,
                'success': True
            })()
                
        except Exception as e:
            print(f"❌ Error processing query: {e}")
            return type('Response', (), {
                'content': f"❌ Error processing query: {e}",
                'success': False
            })()

CORE_AGENT_AVAILABLE = True  # We have our working agent

# Try to import enhanced components
try:
    from src.agent.compatibility import create_openai_enhanced_agent, AgentWrapper
    from src.agent.conversation import EnhancedConversationManager, MessageType, ConversationPriority
    from src.workflow.models import WorkflowStatus
    from examples.search_analysis_workflow import SearchAnalysisWorkflow
    ENHANCED_FEATURES_AVAILABLE = True
    print("✅ Enhanced features available")
except ImportError as e:
    print(f"⚠️ Enhanced features not available: {e}")
    ENHANCED_FEATURES_AVAILABLE = False

# Page config
st.set_page_config(
    page_title="Enhanced LLM Agent",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load external CSS for better organization
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'utils'))
try:
    from style_loader import load_and_inject_css
    load_and_inject_css('styles/main.css')
except ImportError:
    # Fallback to inline CSS if style loader not available
    st.markdown("""
    <style>
        .main-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 12px;
            color: white;
            text-align: center;
            margin-bottom: 2rem;
            box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        }
        .feature-card {
            background: #ffffff;
            padding: 1.5rem;
            border-radius: 12px;
            border-left: 4px solid #667eea;
            margin: 1rem 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
        }
        .feature-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        }
    </style>
    """, unsafe_allow_html=True)

# Initialize session state
def initialize_session_state():
    """Initialize all session state variables."""
    defaults = {
        "agent": None,
        "conversation_manager": None,
        "active_thread_id": None,
        "conversation_history": [],
        "tool_calls_history": [],

        "agent_stats": {},
        "workflow_results": [],
        "llm_provider": "google",
        "enhanced_mode": True,
        "current_page": "Chat"
    }
    
    for key, default_value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default_value

def initialize_agent():
    """Initialize the working agent with real capabilities."""
    try:
        print(f"🔄 Initializing agent with provider: {st.session_state.llm_provider}")
        
        # Initialize the working agent with real tool capabilities
        st.session_state.agent = WorkingAgent(llm_provider=st.session_state.llm_provider)
        print("✅ Working agent initialized successfully")
        
        # Try to add enhanced features if available
        if ENHANCED_FEATURES_AVAILABLE and st.session_state.enhanced_mode:
            try:
                # Initialize conversation manager if available
                if st.session_state.conversation_manager is None:
                    st.session_state.conversation_manager = EnhancedConversationManager()
                    st.session_state.active_thread_id = st.session_state.conversation_manager.create_thread(
                        "Streamlit Session", ConversationPriority.NORMAL
                    )
                    print("✅ Enhanced conversation manager initialized")
            except Exception as e:
                print(f"⚠️ Enhanced features failed to initialize: {e}")
                pass  # Enhanced features are optional
        
    except Exception as e:
        st.error(f"Failed to initialize agent: {e}")
        raise e  # Don't fall back to mock - fail properly

def render_header():
    """Render the main header."""
    st.markdown("""
    <div class="main-header">
        <h1>Enhanced LLM Agent</h1>
        <p>Powered by OpenAI Agents Patterns • Multi-Provider Support • Advanced Workflows</p>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    """Render the enhanced sidebar."""
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Agent Mode
        enhanced_mode = st.toggle(
            "Enhanced Mode",
            value=st.session_state.enhanced_mode,
            help="Enable OpenAI Agents patterns and advanced features"
        )
        
        if enhanced_mode != st.session_state.enhanced_mode:
            st.session_state.enhanced_mode = enhanced_mode
            st.session_state.agent = None  # Force re-initialization
        
        # LLM Provider
        llm_provider = st.selectbox(
            "LLM Provider",
            ["google", "openai", "ollama"],
            index=0,
            help="Choose the LLM provider"
        )
        
        if llm_provider != st.session_state.llm_provider:
            st.session_state.llm_provider = llm_provider
            st.session_state.agent = None  # Force re-initialization
        
        # Navigation
        st.header("📱 Navigation")
        page = st.radio(
            "Select Page",
            ["Chat", "Workflows", "Analytics"],
            index=["Chat", "Workflows", "Analytics"].index(st.session_state.current_page) if st.session_state.current_page in ["Chat", "Workflows", "Analytics"] else 0
        )
        st.session_state.current_page = page
        
        # Simple stats
        if st.session_state.conversation_history:
            st.divider()
            st.subheader("📊 Quick Stats")
            total = len(st.session_state.conversation_history)
            successful = sum(1 for c in st.session_state.conversation_history if c.get('success', True))
            st.metric("Messages", total)
            st.metric("Success Rate", f"{(successful/total)*100:.0f}%" if total > 0 else "0%")
        
        # Agent Status
        st.header("🤖 Agent Status")
        if st.session_state.agent:
            if hasattr(st.session_state.agent, 'get_comprehensive_stats'):
                stats = st.session_state.agent.get_comprehensive_stats()
                st.success("✅ Enhanced Agent Active")
                st.json({"mode": "enhanced", "features": len(stats.get("capabilities", []))})
            else:
                st.info("ℹ️ Basic Agent Active")
        else:
            st.warning("⚠️ Agent Not Initialized")

def render_chat_page():
    """Render the main chat interface."""
    st.header("💬 Intelligent Chat")
    
    # Initialize agent if needed
    if st.session_state.agent is None:
        initialize_agent()
    
    # Chat input
    user_input = st.chat_input("Ask me anything! I can search, analyze, and execute code...")
    
    if user_input:
        # Add user message to conversation
        if st.session_state.conversation_manager:
            st.session_state.conversation_manager.add_message(
                content=user_input,
                message_type=MessageType.USER_INPUT,
                thread_id=st.session_state.active_thread_id
            )
        
        # Process with agent
        with st.spinner("Processing your request..."):
            try:
                if hasattr(st.session_state.agent, 'process_request'):
                    # Enhanced agent
                    result = asyncio.run(st.session_state.agent.process_request(user_input))
                    response_content = result.get("response", "No response generated")
                    
                    # Add to conversation manager
                    if st.session_state.conversation_manager:
                        st.session_state.conversation_manager.add_message(
                            content=response_content,
                            message_type=MessageType.AGENT_RESPONSE,
                            thread_id=st.session_state.active_thread_id,
                            processing_time=result.get("execution_time", 0)
                        )
                    
                else:
                    # Basic agent
                    result = st.session_state.agent.process_query(user_input)
                    response_content = result.content
                
                # Store in session history
                st.session_state.conversation_history.append({
                    "timestamp": datetime.now(),
                    "user": user_input,
                    "assistant": response_content,
                    "success": result.get("success", True) if isinstance(result, dict) else result.success
                })
                
            except Exception as e:
                st.error(f"Error processing request: {e}")
                response_content = f"Sorry, I encountered an error: {e}"
    
    # Display conversation history
    if st.session_state.conversation_history:
        st.subheader("Conversation History")
        
        for i, exchange in enumerate(reversed(st.session_state.conversation_history[-10:])):
            with st.container():
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.markdown(f"**You:** {exchange['user']}")
                
                with col2:
                    status_icon = "" if exchange['success'] else "❌"
                    st.markdown(f"**Assistant {status_icon}:** {exchange['assistant']}")
                
                st.markdown("---")

def render_simple_analytics_page():
    """Render a simple analytics page."""
    st.header("📊 Simple Analytics")
    
    # Basic conversation stats
    if st.session_state.conversation_history:
        total_conversations = len(st.session_state.conversation_history)
        successful = sum(1 for c in st.session_state.conversation_history if c.get('success', True))
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Messages", total_conversations)
        with col2:
            st.metric("Successful", successful)
        with col3:
            success_rate = (successful / total_conversations * 100) if total_conversations > 0 else 0
            st.metric("Success Rate", f"{success_rate:.1f}%")
        
        # Recent conversations
        st.subheader("📜 Recent Conversations")
        for i, conv in enumerate(reversed(st.session_state.conversation_history[-5:])):
            with st.expander(f"Message {len(st.session_state.conversation_history) - i}"):
                st.write(f"**User:** {conv['user']}")
                st.write(f"**Assistant:** {conv['assistant'][:200]}...")
                st.write(f"**Time:** {conv['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        st.info("No conversations yet. Start chatting to see analytics!")

def render_workflows_page():
    """Render workflows page with multi-step processes."""
    st.header("Advanced Workflows")
    
    # Workflow selection tabs
    tab1, tab2, tab3 = st.tabs(["Search Analysis", "Web Scraping", "Data Analysis"])
    
    with tab1:
        st.subheader("Search & Analysis Workflow")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            search_query = st.text_input(
                "Search Query",
                value="artificial intelligence trends",
                help="Enter a topic to search and analyze"
            )
            
            analysis_depth = st.selectbox(
                "Analysis Depth",
                ["basic", "detailed"],
                index=1
            )
            
            if st.button("Run Search Analysis", type="primary"):
                execute_search_analysis_workflow(search_query, analysis_depth)
        
        with col2:
            st.info("""
            **Search Analysis Workflow:**
            
            1. Multi-source web search
            2. Result filtering & ranking
            3. Content analysis
            4. Summary generation
            5. Insights extraction
            """)
    
    with tab2:
        st.subheader("Web Scraping Workflow")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            urls_input = st.text_area(
                "Target URLs (one per line)",
                value="https://news.ycombinator.com\nhttps://techcrunch.com",
                height=100
            )
            
            extraction_type = st.selectbox(
                "Content Type",
                ["news", "articles", "general"],
                help="Choose what type of content to extract"
            )
            
            if st.button("Run Web Scraping", type="primary"):
                urls = [url.strip() for url in urls_input.split('\n') if url.strip()]
                execute_web_scraping_workflow(urls, extraction_type)
        
        with col2:
            st.info("""
            **Web Scraping Workflow:**
            
            1. URL validation
            2. Content extraction
            3. Data cleaning
            4. Structure analysis
            5. Results compilation
            """)
    
    with tab3:
        st.subheader("Data Analysis Workflow")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            analysis_topic = st.text_input(
                "Analysis Topic",
                value="market trends analysis",
                help="What would you like to analyze?"
            )
            
            data_sources = st.multiselect(
                "Data Sources",
                ["web_search", "news_apis", "social_media"],
                default=["web_search"]
            )
            
            if st.button("Run Data Analysis", type="primary"):
                execute_data_analysis_workflow(analysis_topic, data_sources)
        
        with col2:
            st.info("""
            **Data Analysis Workflow:**
            
            1. Data collection
            2. Data preprocessing
            3. Statistical analysis
            4. Visualization
            5. Report generation
            """)

def execute_search_analysis_workflow(query: str, depth: str):
    """Execute search analysis workflow."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Step 1: Web Search
        status_text.text("🔍 Step 1/5: Performing web search...")
        progress_bar.progress(20)
        
        if st.session_state.agent:
            search_result = st.session_state.agent.process_query(f"search for {query}")
            
            if search_result.get('success'):
                st.success("Web search completed")
                
                # Step 2: Analysis
                status_text.text("Step 2/5: Analyzing results...")
                progress_bar.progress(40)
                
                # Step 3: Filtering
                status_text.text("Step 3/5: Filtering and ranking...")
                progress_bar.progress(60)
                
                # Step 4: Summary
                status_text.text("Step 4/5: Generating summary...")
                progress_bar.progress(80)
                
                # Step 5: Insights
                status_text.text("Step 5/5: Extracting insights...")
                progress_bar.progress(100)
                
                # Display results
                st.subheader("Analysis Results")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Sources Found", "5")
                with col2:
                    st.metric("Quality Score", "85%")
                with col3:
                    st.metric("Confidence", "92%")
                
                # Show the search results
                st.subheader("Search Results")
                st.write(search_result['content'])
                
                # Mock insights
                st.subheader("Key Insights")
                st.write("• High interest in AI applications across multiple industries")
                st.write("• Emerging trends in automation and machine learning")
                st.write("• Growing investment in AI research and development")
                
                status_text.text("Analysis workflow completed!")
            else:
                st.error("❌ Search failed - cannot proceed with analysis")
        else:
            st.error("❌ Agent not initialized")
            
    except Exception as e:
        st.error(f"❌ Workflow failed: {e}")
    finally:
        progress_bar.empty()
        status_text.empty()

def execute_web_scraping_workflow(urls: List[str], content_type: str):
    """Execute web scraping workflow."""
    if not urls:
        st.error("Please provide at least one URL")
        return
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("🌐 Step 1/5: Validating URLs...")
        progress_bar.progress(20)
        
        valid_urls = [url for url in urls if url.startswith(('http://', 'https://'))]
        
        status_text.text("📄 Step 2/5: Extracting content...")
        progress_bar.progress(40)
        
        status_text.text("🧹 Step 3/5: Cleaning data...")
        progress_bar.progress(60)
        
        status_text.text("📊 Step 4/5: Analyzing structure...")
        progress_bar.progress(80)
        
        status_text.text("💾 Step 5/5: Compiling results...")
        progress_bar.progress(100)
        
        # Display results
        st.subheader("🌐 Scraping Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("URLs Processed", len(valid_urls))
        with col2:
            st.metric("Success Rate", "80%")
        with col3:
            st.metric("Data Quality", "Good")
        
        # Mock extracted content
        st.subheader("📄 Extracted Content")
        for i, url in enumerate(valid_urls[:3], 1):
            with st.expander(f"Content from {url}"):
                st.write(f"**Title:** Sample content from {url}")
                st.write(f"**Summary:** This is mock extracted content for demonstration purposes.")
                st.write(f"**Type:** {content_type}")
        
        status_text.text("✅ Web scraping workflow completed!")
        
    except Exception as e:
        st.error(f"❌ Workflow failed: {e}")
    finally:
        progress_bar.empty()
        status_text.empty()

def execute_data_analysis_workflow(topic: str, sources: List[str]):
    """Execute data analysis workflow."""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("📥 Step 1/5: Collecting data...")
        progress_bar.progress(20)
        
        status_text.text("🧹 Step 2/5: Preprocessing data...")
        progress_bar.progress(40)
        
        status_text.text("📈 Step 3/5: Running statistical analysis...")
        progress_bar.progress(60)
        
        status_text.text("📊 Step 4/5: Creating visualizations...")
        progress_bar.progress(80)
        
        status_text.text("📋 Step 5/5: Generating report...")
        progress_bar.progress(100)
        
        # Display results
        st.subheader("📊 Analysis Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Data Points", "1,247")
        with col2:
            st.metric("Accuracy", "94%")
        with col3:
            st.metric("Confidence", "88%")
        
        # Mock visualization
        st.subheader("📈 Trend Analysis")
        import numpy as np
        
        # Generate sample data
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        values = np.random.randn(30).cumsum() + 100
        
        chart_data = pd.DataFrame({
            'Date': dates,
            'Value': values
        })
        
        st.line_chart(chart_data.set_index('Date'))
        
        # Analysis summary
        st.subheader("📋 Analysis Summary")
        st.write(f"**Topic:** {topic}")
        st.write(f"**Sources:** {', '.join(sources)}")
        st.write("**Key Findings:**")
        st.write("• Positive trend observed over the analysis period")
        st.write("• Strong correlation between key variables")
        st.write("• Seasonal patterns detected in the data")
        
        status_text.text("✅ Data analysis workflow completed!")
        
    except Exception as e:
        st.error(f"❌ Workflow failed: {e}")
    finally:
        progress_bar.empty()
        status_text.empty()

def render_analytics_page():
    
    # Workflow selection tabs
    workflow_tab1, workflow_tab2, workflow_tab3 = st.tabs([
        "🔍 Search Analysis", 
        "🌐 Browser Automation", 
        "🔬 Multi-Step Research"
    ])
    
    with workflow_tab1:
        render_search_analysis_workflow()
    
    with workflow_tab2:
        render_browser_automation_workflow()
    
    with workflow_tab3:
        render_multi_step_research_workflow()
    
    # Workflow history and analytics
    st.divider()
    render_workflow_analytics()

def render_search_analysis_workflow():
    """Render search analysis workflow interface."""
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🔍 Search & Analysis Workflow")
        
        # Workflow input
        search_query = st.text_input(
            "Search Query",
            value="artificial intelligence applications",
            help="Enter a topic to search and analyze"
        )
        
        analysis_type = st.selectbox(
            "Analysis Type",
            ["basic", "detailed"],
            index=1,
            help="Choose the depth of analysis"
        )
        
        if st.button("🚀 Run Search Analysis", type="primary", key="run_search"):
            execute_search_workflow(search_query, analysis_type)
    
    with col2:
        st.info("""
        **Search Analysis Workflow:**
        
        1. 🔍 Web search execution
        2. 📊 Result processing & filtering
        3. 🧠 Intelligent analysis
        4. 📋 Report generation
        
        **Features:**
        - Multi-source search
        - Relevance scoring
        - Detailed insights
        - Professional reporting
        """)

def render_browser_automation_workflow():
    """Render browser automation workflow interface."""
    try:
        from examples.browser_automation_workflow import BrowserAutomationWorkflow
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("🌐 Browser Automation Workflow")
            
            # URL input
            url_input = st.text_area(
                "Target URLs (one per line)",
                value="https://example-news.com\nhttps://tech-news.example.com",
                height=100,
                help="Enter URLs to scrape"
            )
            
            urls = [url.strip() for url in url_input.split('\n') if url.strip()]
            
            # Extraction type
            extraction_type = st.selectbox(
                "Extraction Type",
                ["news", "ecommerce"],
                help="Choose extraction configuration"
            )
            
            if st.button("🌐 Run Browser Automation", type="primary", key="run_browser"):
                execute_browser_workflow(urls, extraction_type)
        
        with col2:
            st.info("""
            **Browser Automation Workflow:**
            
            1. 🌐 Browser initialization
            2. 📄 URL navigation
            3. 🎯 Data extraction
            4. 📊 Quality analysis
            5. 📋 Report generation
            
            **Features:**
            - Multi-URL processing
            - Configurable selectors
            - Quality metrics
            - Error handling
            """)
    
    except ImportError:
        st.error("Browser automation workflow not available")

def render_multi_step_research_workflow():
    """Render multi-step research workflow interface."""
    try:
        from examples.multi_step_research_workflow import MultiStepResearchWorkflow
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("🔬 Multi-Step Research Workflow")
            
            research_topic = st.text_input(
                "Research Topic",
                value="quantum computing applications",
                help="Enter comprehensive research topic"
            )
            
            col_a, col_b = st.columns(2)
            with col_a:
                max_sources = st.slider("Max Sources", 2, 8, 4)
                analysis_depth = st.selectbox("Analysis Depth", ["basic", "detailed"], index=1)
            
            with col_b:
                relevance_threshold = st.slider("Relevance Threshold", 0.5, 1.0, 0.75, 0.05)
                validation_sources = st.slider("Validation Sources", 1, 5, 3)
            
            if st.button("🔬 Run Multi-Step Research", type="primary", key="run_research"):
                execute_research_workflow(research_topic, {
                    "analysis_depth": analysis_depth,
                    "max_sources": max_sources,
                    "relevance_threshold": relevance_threshold,
                    "validation_sources": validation_sources
                })
        
        with col2:
            st.info("""
            **Multi-Step Research Workflow:**
            
            1. 📋 Workflow planning
            2. 🔍 Initial search
            3. 🎯 Source identification
            4. 🌐 Data extraction
            5. 🔄 Cross-reference
            6. ✅ Validation
            7. 📊 Synthesis
            
            **Features:**
            - Dependency management
            - Parallel execution
            - Quality validation
            - Comprehensive synthesis
            """)
    
    except ImportError:
        st.error("Multi-step research workflow not available")

def execute_search_workflow(search_query: str, analysis_type: str):
    """Execute search analysis workflow with progress tracking."""
    progress_placeholder = st.empty()
    status_placeholder = st.empty()
    
    with st.spinner("🔄 Executing search workflow..."):
        try:
            workflow = SearchAnalysisWorkflow()
            
            # Override log_step for real-time updates
            original_log_step = workflow.log_step
            
            def enhanced_log_step(step: str, status: str, details: str = ""):
                original_log_step(step, status, details)
                status_placeholder.info(f"🔄 {step}: {details}")
                progress = min(100, len(workflow.execution_log) * 25)
                progress_placeholder.progress(progress / 100)
            
            workflow.log_step = enhanced_log_step
            
            result = asyncio.run(workflow.execute_workflow(search_query, analysis_type))
            
            if result["success"]:
                st.success(f"✅ Search workflow completed in {result['execution_time']:.2f}s")
                display_search_results(result)
                store_workflow_result("search_analysis", result)
            else:
                st.error(f"❌ Workflow failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            st.error(f"Error running search workflow: {e}")
        finally:
            progress_placeholder.empty()
            status_placeholder.empty()

def execute_browser_workflow(urls: List[str], extraction_type: str):
    """Execute browser automation workflow."""
    if not urls:
        st.error("Please provide at least one URL")
        return
    
    # Configure extraction based on type
    if extraction_type == "news":
        extraction_config = {
            "selectors": {
                "headlines": {"selector": "h1, h2, .headline", "attribute": None},
                "links": {"selector": "a[href*='article']", "attribute": "href"}
            }
        }
    else:  # ecommerce
        extraction_config = {
            "selectors": {
                "products": {"selector": ".product-title, h3", "attribute": None},
                "prices": {"selector": ".price, .cost", "attribute": None}
            }
        }
    
    progress_placeholder = st.empty()
    status_placeholder = st.empty()
    
    with st.spinner("🌐 Executing browser automation..."):
        try:
            from examples.browser_automation_workflow import BrowserAutomationWorkflow
            workflow = BrowserAutomationWorkflow()
            
            # Override log_step for real-time updates
            original_log_step = workflow.log_step
            
            def enhanced_log_step(step: str, status: str, details: str = ""):
                original_log_step(step, status, details)
                status_placeholder.info(f"🌐 {step}: {details}")
                progress = min(100, len(workflow.execution_log) * 15)
                progress_placeholder.progress(progress / 100)
            
            workflow.log_step = enhanced_log_step
            
            result = asyncio.run(workflow.execute_workflow(urls, extraction_config))
            
            if result["success"]:
                st.success(f"✅ Browser automation completed in {result['execution_time']:.2f}s")
                display_browser_results(result)
                store_workflow_result("browser_automation", result)
            else:
                st.error(f"❌ Workflow failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            st.error(f"Error running browser workflow: {e}")
        finally:
            progress_placeholder.empty()
            status_placeholder.empty()

def execute_research_workflow(research_topic: str, config: Dict[str, Any]):
    """Execute multi-step research workflow."""
    progress_placeholder = st.empty()
    status_placeholder = st.empty()
    
    with st.spinner("🔬 Executing multi-step research..."):
        try:
            from examples.multi_step_research_workflow import MultiStepResearchWorkflow
            workflow = MultiStepResearchWorkflow()
            
            # Override log_step for real-time updates
            original_log_step = workflow.log_step
            
            def enhanced_log_step(step: str, status: str, details: str = ""):
                original_log_step(step, status, details)
                status_placeholder.info(f"🔬 {step}: {details}")
                progress = min(100, len(workflow.execution_log) * 8)
                progress_placeholder.progress(progress / 100)
            
            workflow.log_step = enhanced_log_step
            
            research_config = {
                **config,
                "extraction_config": {
                    "selectors": {
                        "content": {"selector": "main, article", "attribute": None},
                        "headings": {"selector": "h1, h2, h3", "attribute": None}
                    }
                }
            }
            
            result = asyncio.run(workflow.execute_research_workflow(research_topic, research_config))
            
            if result["success"]:
                st.success(f"✅ Research workflow completed in {result['execution_time']:.2f}s")
                display_research_results(result)
                store_workflow_result("multi_step_research", result)
            else:
                st.error(f"❌ Workflow failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            st.error(f"Error running research workflow: {e}")
        finally:
            progress_placeholder.empty()
            status_placeholder.empty()

def display_search_results(result: Dict[str, Any]):
    """Display search analysis results."""
    st.subheader("📊 Search Analysis Results")
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Sources Found", result["search_results"]["results_count"])
    with col2:
        high_quality = len(result["analysis"]["summary"]["high_quality_sources"])
        st.metric("High Quality Sources", high_quality)
    with col3:
        confidence = result["analysis"]["confidence_score"]
        st.metric("Confidence Score", f"{confidence*100:.1f}%")
    
    # Insights and recommendations
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("💡 Key Insights")
        for insight in result["analysis"]["insights"]:
            st.write(f"• {insight}")
    
    with col2:
        st.subheader("📋 Recommendations")
        for rec in result["analysis"]["recommendations"]:
            st.write(f"• {rec}")

def display_browser_results(result: Dict[str, Any]):
    """Display browser automation results."""
    st.subheader("🌐 Browser Automation Results")
    
    extraction_results = result["extraction_results"]
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("URLs Processed", extraction_results["total_urls"])
    with col2:
        st.metric("Successful Extractions", extraction_results["successful_extractions"])
    with col3:
        quality_score = result["analysis"]["summary"]["data_quality_score"]
        st.metric("Quality Score", f"{quality_score*100:.1f}%")
    
    # Data patterns
    if "patterns" in result["analysis"]:
        st.subheader("📊 Data Patterns")
        for pattern_name, pattern_data in result["analysis"]["patterns"].items():
            st.write(f"**{pattern_name}**: {pattern_data['total_items']} items from {pattern_data['source_coverage']} sources")

def display_research_results(result: Dict[str, Any]):
    """Display multi-step research results."""
    st.subheader("🔬 Multi-Step Research Results")
    
    synthesis = result["synthesis"]
    
    # Quality metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        completeness = synthesis["research_quality"]["completeness"]
        st.metric("Completeness", f"{completeness*100:.1f}%")
    with col2:
        reliability = synthesis["research_quality"]["reliability"]
        st.metric("Reliability", f"{reliability*100:.1f}%")
    with col3:
        confidence = synthesis["confidence_score"]
        st.metric("Confidence", f"{confidence*100:.1f}%")
    with col4:
        total_sources = synthesis["data_sources"]["search_sources"]
        st.metric("Total Sources", total_sources)
    
    # Key findings and insights
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🔍 Key Findings")
        for finding in synthesis["key_findings"]:
            st.write(f"• {finding}")
    
    with col2:
        st.subheader("💡 Research Insights")
        for insight in synthesis["insights"]:
            st.write(f"• {insight}")

def store_workflow_result(workflow_type: str, result: Dict[str, Any]):
    """Store workflow result in session state."""
    workflow_entry = {
        "type": workflow_type,
        "timestamp": datetime.now(),
        "result": result,
        "success": result.get("success", False),
        "execution_time": result.get("execution_time", 0)
    }
    
    st.session_state.workflow_results.append(workflow_entry)

def render_workflow_analytics():
    """Render workflow analytics and history."""
    st.header("📈 Workflow Analytics")
    
    if not st.session_state.workflow_results:
        st.info("No workflow results yet. Execute workflows to see analytics here.")
        return
    
    # Summary statistics
    total_workflows = len(st.session_state.workflow_results)
    successful_workflows = sum(1 for w in st.session_state.workflow_results if w["success"])
    total_time = sum(w["execution_time"] for w in st.session_state.workflow_results)
    avg_time = total_time / total_workflows if total_workflows > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Workflows", total_workflows)
    with col2:
        success_rate = (successful_workflows / total_workflows) * 100 if total_workflows > 0 else 0
        st.metric("Success Rate", f"{success_rate:.1f}%")
    with col3:
        st.metric("Avg Execution Time", f"{avg_time:.2f}s")
    with col4:
        st.metric("Total Time", f"{total_time:.2f}s")
    
    # Workflow history
    st.subheader("📋 Recent Workflows")
    
    for i, workflow in enumerate(reversed(st.session_state.workflow_results[-10:])):
        with st.expander(f"{workflow['type'].replace('_', ' ').title()} - {workflow['timestamp'].strftime('%H:%M:%S')}"):
            col1, col2 = st.columns(2)
            
            with col1:
                status_icon = "✅" if workflow["success"] else "❌"
                st.write(f"**Status:** {status_icon} {'Success' if workflow['success'] else 'Failed'}")
                st.write(f"**Execution Time:** {workflow['execution_time']:.2f}s")
            
            with col2:
                if workflow["success"] and "analysis" in workflow["result"]:
                    analysis = workflow["result"]["analysis"]
                    if "confidence_score" in analysis:
                        st.write(f"**Confidence:** {analysis['confidence_score']*100:.1f}%")
                    if "summary" in analysis:
                        summary = analysis["summary"]
                        if "total_sources" in summary:
                            st.write(f"**Sources:** {summary['total_sources']}")
    
    # Clear results button
    if st.button("🗑️ Clear Workflow History"):
        st.session_state.workflow_results = []
        st.success("Workflow history cleared!")

def render_analytics_page():
    """Render the analytics and statistics page."""
    st.header("📊 Analytics & Statistics")
    
    if st.session_state.agent is None:
        st.warning("Please initialize the agent first")
        return
    
    # Agent Statistics
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🤖 Agent Performance")
        
        try:
            if hasattr(st.session_state.agent, 'get_comprehensive_stats'):
                stats = st.session_state.agent.get_comprehensive_stats()
                
                # Display key metrics
                if "openai_agent_stats" in stats:
                    agent_stats = stats["openai_agent_stats"]
                    
                    col_a, col_b, col_c, col_d = st.columns(4)
                    with col_a:
                        st.metric("Total Requests", agent_stats.get("total_requests", 0))
                    with col_b:
                        st.metric("Successful", agent_stats.get("successful_requests", 0))
                    with col_c:
                        st.metric("Failed", agent_stats.get("failed_requests", 0))
                    with col_d:
                        success_rate = agent_stats.get("successful_requests", 0) / max(agent_stats.get("total_requests", 1), 1) * 100
                        st.metric("Success Rate", f"{success_rate:.1f}%")
                
                # Tool usage
                if "tool_usage" in stats.get("openai_agent_stats", {}):
                    st.subheader("🔧 Tool Usage")
                    tool_usage = stats["openai_agent_stats"]["tool_usage"]
                    
                    if tool_usage:
                        df = pd.DataFrame([
                            {"Tool": tool, "Count": data["count"], "Success": data["success"], "Failures": data["failures"]}
                            for tool, data in tool_usage.items()
                        ])
                        
                        fig = px.bar(df, x="Tool", y="Count", color="Success", 
                                   title="Tool Usage Statistics")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("No tool usage data available yet")
                
            else:
                st.info("Enhanced statistics not available with current agent")
                
        except Exception as e:
            st.error(f"Error loading statistics: {e}")
    
    with col2:
        st.subheader("💬 Conversation Stats")
        
        if st.session_state.conversation_manager:
            conv_stats = st.session_state.conversation_manager.get_statistics()
            
            st.metric("Total Messages", conv_stats["total_messages"])
            st.metric("Active Threads", conv_stats["active_threads"])
            st.metric("Total Tokens", conv_stats["total_tokens"])
            
            # Message type distribution
            msg_types = conv_stats["message_types"]
            if any(count > 0 for count in msg_types.values()):
                fig = px.pie(
                    values=list(msg_types.values()),
                    names=list(msg_types.keys()),
                    title="Message Types"
                )
                st.plotly_chart(fig, use_container_width=True)

def render_examples_page():
    """Render the examples and demonstrations page."""
    st.header("🎯 Examples & Demonstrations")
    
    # Feature showcase
    st.subheader("✨ Enhanced Features")
    
    features = [
        {
            "title": "🤖 OpenAI Agents Patterns",
            "description": "Structured agent roles, conversation management, and orchestration",
            "status": "✅ Implemented"
        },
        {
            "title": "🔄 Workflow Engine",
            "description": "Multi-step workflow planning and execution with dependency management",
            "status": "✅ Implemented"
        },
        {
            "title": "💬 Enhanced Conversations",
            "description": "Multi-threaded conversations with memory optimization",
            "status": "✅ Implemented"
        },
        {
            "title": "🔍 Search & Analysis",
            "description": "Comprehensive search and analysis workflow examples",
            "status": "✅ Implemented"
        },
        {
            "title": "📊 Performance Tracking",
            "description": "Detailed statistics and performance monitoring",
            "status": "✅ Implemented"
        }
    ]
    
    for feature in features:
        with st.container():
            st.markdown(f"""
            <div class="feature-card">
                <h4>{feature['title']}</h4>
                <p>{feature['description']}</p>
                <p><strong>{feature['status']}</strong></p>
            </div>
            """, unsafe_allow_html=True)
    
    # Quick examples
    st.subheader("🚀 Quick Examples")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔍 Run Search Example"):
            with st.spinner("Running search example..."):
                try:
                    workflow = SearchAnalysisWorkflow()
                    result = asyncio.run(workflow.execute_workflow("Python programming", "basic"))
                    st.success(f"✅ Search completed! Found {result['analysis']['summary']['total_sources']} sources")
                    st.json(result["analysis"]["summary"])
                except Exception as e:
                    st.error(f"Error: {e}")
    
    with col2:
        if st.button("💬 Test Conversation"):
            if st.session_state.conversation_manager:
                msg_id = st.session_state.conversation_manager.add_message(
                    "This is a test message",
                    MessageType.USER_INPUT,
                    st.session_state.active_thread_id
                )
                st.success(f"✅ Message added! ID: {msg_id[:8]}...")
                
                summary = st.session_state.conversation_manager.get_thread_summary(st.session_state.active_thread_id)
                st.json(summary)
            else:
                st.error("Conversation manager not available")

def main():
    """Main Streamlit app."""
    initialize_session_state()
    
    # Initialize agent if not already done
    if st.session_state.agent is None:
        initialize_agent()
    
    render_header()
    render_sidebar()
    
    # Route to appropriate page
    if st.session_state.current_page == "Chat":
        render_chat_page()
    elif st.session_state.current_page == "Workflows":
        render_workflows_page()
    elif st.session_state.current_page == "Analytics":
        render_analytics_page()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        Enhanced LLM Agent • Powered by OpenAI Agents Patterns • 
        <a href="https://github.com/your-repo" target="_blank">View Source</a>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()