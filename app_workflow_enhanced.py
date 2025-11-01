"""Enhanced Streamlit interface with comprehensive workflow visualization and execution."""

import streamlit as st
import asyncio
import json
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from typing import Dict, List, Any, Optional

# Add src to path
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Import workflow examples
from examples.search_analysis_workflow import SearchAnalysisWorkflow
from examples.browser_automation_workflow import BrowserAutomationWorkflow
from examples.multi_step_research_workflow import MultiStepResearchWorkflow

# Page config
st.set_page_config(
    page_title="Workflow-Enhanced LLM Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for workflow interface
st.markdown("""
<style>
    .workflow-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    }
    
    .workflow-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e1e5e9;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(0,0,0,0.05);
        transition: transform 0.2s ease;
    }
    
    .workflow-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.1);
    }
    
    .step-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        margin: 0.5rem 0;
    }
    
    .step-card.running {
        border-left-color: #ffc107;
        background: #fff8e1;
    }
    
    .step-card.failed {
        border-left-color: #dc3545;
        background: #ffebee;
    }
    
    .metric-container {
        display: flex;
        justify-content: space-around;
        margin: 1rem 0;
    }
    
    .metric-box {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        min-width: 120px;
    }
    
    .status-success { color: #28a745; font-weight: bold; }
    .status-warning { color: #ffc107; font-weight: bold; }
    .status-error { color: #dc3545; font-weight: bold; }
    .status-running { color: #007bff; font-weight: bold; }
    
    .progress-container {
        background: #f0f0f0;
        border-radius: 10px;
        padding: 4px;
        margin: 1rem 0;
    }
    
    .progress-bar {
        background: linear-gradient(90deg, #28a745, #20c997);
        height: 20px;
        border-radius: 6px;
        transition: width 0.3s ease;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
def initialize_session_state():
    """Initialize workflow-specific session state."""
    defaults = {
        "workflow_results": {},
        "active_workflows": {},
        "workflow_history": [],
        "selected_workflow": "search_analysis",
        "workflow_configs": {},
        "execution_logs": {},
        "workflow_stats": {
            "total_executed": 0,
            "successful": 0,
            "failed": 0,
            "total_execution_time": 0
        }
    }
    
    for key, default_value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default_value

def render_header():
    """Render the workflow interface header."""
    st.markdown("""
    <div class="workflow-header">
        <h1>🔬 Workflow-Enhanced LLM Agent</h1>
        <p>Advanced Multi-Step Workflows • Real-time Visualization • Comprehensive Analytics</p>
        <p><strong>Search Analysis • Browser Automation • Multi-Step Research</strong></p>
    </div>
    """, unsafe_allow_html=True)

def render_workflow_selector():
    """Render workflow selection interface."""
    st.header("🚀 Workflow Selection")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="workflow-card">
            <h3>🔍 Search Analysis</h3>
            <p>Comprehensive web search with intelligent analysis and reporting</p>
            <ul>
                <li>Multi-source search</li>
                <li>Relevance scoring</li>
                <li>Detailed analysis</li>
                <li>Professional reporting</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Select Search Analysis", key="select_search", use_container_width=True):
            st.session_state.selected_workflow = "search_analysis"
    
    with col2:
        st.markdown("""
        <div class="workflow-card">
            <h3>🌐 Browser Automation</h3>
            <p>Automated web scraping and data extraction with quality analysis</p>
            <ul>
                <li>Multi-URL processing</li>
                <li>Configurable selectors</li>
                <li>Data quality metrics</li>
                <li>Error handling</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Select Browser Automation", key="select_browser", use_container_width=True):
            st.session_state.selected_workflow = "browser_automation"
    
    with col3:
        st.markdown("""
        <div class="workflow-card">
            <h3>🔬 Multi-Step Research</h3>
            <p>Complex research combining search, extraction, and synthesis</p>
            <ul>
                <li>Dependency management</li>
                <li>Parallel execution</li>
                <li>Cross-reference analysis</li>
                <li>Comprehensive synthesis</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Select Multi-Step Research", key="select_research", use_container_width=True):
            st.session_state.selected_workflow = "multi_step_research"

def render_workflow_configuration():
    """Render workflow configuration interface."""
    st.header(f"⚙️ Configure {st.session_state.selected_workflow.replace('_', ' ').title()}")
    
    if st.session_state.selected_workflow == "search_analysis":
        render_search_analysis_config()
    elif st.session_state.selected_workflow == "browser_automation":
        render_browser_automation_config()
    elif st.session_state.selected_workflow == "multi_step_research":
        render_multi_step_research_config()

def render_search_analysis_config():
    """Render search analysis workflow configuration."""
    col1, col2 = st.columns(2)
    
    with col1:
        search_query = st.text_input(
            "Search Query",
            value="artificial intelligence applications",
            help="Enter the topic you want to research"
        )
        
        analysis_type = st.selectbox(
            "Analysis Depth",
            ["basic", "detailed"],
            index=1,
            help="Choose the depth of analysis"
        )
    
    with col2:
        st.info("**Search Analysis Workflow**\n\n"
                "1. Perform comprehensive web search\n"
                "2. Process and filter results\n"
                "3. Analyze content and relevance\n"
                "4. Generate detailed report")
    
    config = {
        "search_query": search_query,
        "analysis_type": analysis_type
    }
    
    st.session_state.workflow_configs["search_analysis"] = config
    
    if st.button("🚀 Execute Search Analysis", key="exec_search", use_container_width=True):
        execute_workflow("search_analysis", config)

def render_browser_automation_config():
    """Render browser automation workflow configuration."""
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Target URLs")
        url_input = st.text_area(
            "URLs (one per line)",
            value="https://example-news.com\nhttps://tech-news.example.com\nhttps://business-news.example.com",
            height=100,
            help="Enter URLs to scrape, one per line"
        )
        
        urls = [url.strip() for url in url_input.split('\n') if url.strip()]
        
        st.subheader("Extraction Configuration")
        extraction_type = st.selectbox(
            "Extraction Type",
            ["news", "ecommerce", "custom"],
            help="Choose predefined extraction configuration"
        )
    
    with col2:
        st.info("**Browser Automation Workflow**\n\n"
                "1. Initialize browser sessions\n"
                "2. Navigate to target URLs\n"
                "3. Extract data using selectors\n"
                "4. Process and analyze data\n"
                "5. Generate quality report")
        
        if extraction_type == "custom":
            st.subheader("Custom Selectors")
            custom_selectors = st.text_area(
                "Selectors (JSON format)",
                value='{\n  "titles": {"selector": "h1, h2", "attribute": null},\n  "links": {"selector": "a", "attribute": "href"}\n}',
                height=100
            )
    
    # Configure extraction based on type
    if extraction_type == "news":
        extraction_config = {
            "selectors": {
                "headlines": {"selector": "h1, h2, .headline, .title", "attribute": None},
                "links": {"selector": "a[href*='article'], a[href*='news']", "attribute": "href"},
                "timestamps": {"selector": ".date, .timestamp, time", "attribute": None}
            }
        }
    elif extraction_type == "ecommerce":
        extraction_config = {
            "selectors": {
                "product_names": {"selector": ".product-title, .item-name, h3", "attribute": None},
                "prices": {"selector": ".price, .cost, .amount", "attribute": None},
                "ratings": {"selector": ".rating, .stars, .score", "attribute": None}
            }
        }
    else:
        try:
            extraction_config = {"selectors": json.loads(custom_selectors)}
        except:
            extraction_config = {"selectors": {}}
            st.error("Invalid JSON format for custom selectors")
    
    config = {
        "target_urls": urls,
        "extraction_config": extraction_config
    }
    
    st.session_state.workflow_configs["browser_automation"] = config
    
    if st.button("🌐 Execute Browser Automation", key="exec_browser", use_container_width=True):
        execute_workflow("browser_automation", config)

def render_multi_step_research_config():
    """Render multi-step research workflow configuration."""
    col1, col2 = st.columns(2)
    
    with col1:
        research_topic = st.text_input(
            "Research Topic",
            value="quantum computing applications",
            help="Enter the topic for comprehensive research"
        )
        
        analysis_depth = st.selectbox(
            "Analysis Depth",
            ["basic", "detailed"],
            index=1
        )
        
        max_sources = st.slider(
            "Maximum Sources",
            min_value=2,
            max_value=10,
            value=4,
            help="Maximum number of sources to analyze in detail"
        )
        
        relevance_threshold = st.slider(
            "Relevance Threshold",
            min_value=0.5,
            max_value=1.0,
            value=0.75,
            step=0.05,
            help="Minimum relevance score for source selection"
        )
    
    with col2:
        st.info("**Multi-Step Research Workflow**\n\n"
                "1. **Planning**: Analyze dependencies\n"
                "2. **Search**: Comprehensive web search\n"
                "3. **Source Analysis**: Identify key sources\n"
                "4. **Extraction**: Detailed data extraction\n"
                "5. **Cross-Reference**: Validate findings\n"
                "6. **Synthesis**: Generate final report")
        
        st.subheader("Advanced Options")
        validation_sources = st.number_input(
            "Validation Sources",
            min_value=1,
            max_value=5,
            value=3,
            help="Number of sources for fact-checking"
        )
        
        comparison_depth = st.selectbox(
            "Comparison Depth",
            ["standard", "comprehensive"],
            index=1
        )
    
    config = {
        "analysis_depth": analysis_depth,
        "max_sources": max_sources,
        "relevance_threshold": relevance_threshold,
        "comparison_depth": comparison_depth,
        "validation_sources": validation_sources,
        "extraction_config": {
            "selectors": {
                "main_content": {"selector": "main, article, .content", "attribute": None},
                "headings": {"selector": "h1, h2, h3", "attribute": None},
                "links": {"selector": "a[href]", "attribute": "href"}
            }
        }
    }
    
    st.session_state.workflow_configs["multi_step_research"] = {
        "research_topic": research_topic,
        "research_config": config
    }
    
    if st.button("🔬 Execute Multi-Step Research", key="exec_research", use_container_width=True):
        execute_workflow("multi_step_research", {
            "research_topic": research_topic,
            "research_config": config
        })

def execute_workflow(workflow_type: str, config: Dict[str, Any]):
    """Execute the selected workflow."""
    workflow_id = f"{workflow_type}_{int(time.time())}"
    
    # Initialize workflow tracking
    st.session_state.active_workflows[workflow_id] = {
        "type": workflow_type,
        "config": config,
        "status": "running",
        "start_time": datetime.now(),
        "steps": [],
        "current_step": None
    }
    
    # Create placeholder for real-time updates
    status_placeholder = st.empty()
    progress_placeholder = st.empty()
    
    try:
        # Execute workflow based on type
        if workflow_type == "search_analysis":
            result = asyncio.run(execute_search_analysis_workflow(config, status_placeholder, progress_placeholder))
        elif workflow_type == "browser_automation":
            result = asyncio.run(execute_browser_automation_workflow(config, status_placeholder, progress_placeholder))
        elif workflow_type == "multi_step_research":
            result = asyncio.run(execute_multi_step_research_workflow(config, status_placeholder, progress_placeholder))
        
        # Update workflow status
        st.session_state.active_workflows[workflow_id]["status"] = "completed"
        st.session_state.active_workflows[workflow_id]["end_time"] = datetime.now()
        st.session_state.active_workflows[workflow_id]["result"] = result
        
        # Update statistics
        st.session_state.workflow_stats["total_executed"] += 1
        if result.get("success", False):
            st.session_state.workflow_stats["successful"] += 1
        else:
            st.session_state.workflow_stats["failed"] += 1
        
        execution_time = result.get("execution_time", 0)
        st.session_state.workflow_stats["total_execution_time"] += execution_time
        
        # Store result
        st.session_state.workflow_results[workflow_id] = result
        
        # Add to history
        st.session_state.workflow_history.append({
            "id": workflow_id,
            "type": workflow_type,
            "timestamp": datetime.now(),
            "success": result.get("success", False),
            "execution_time": execution_time
        })
        
        st.success(f"✅ Workflow completed successfully in {execution_time:.2f}s!")
        
    except Exception as e:
        st.session_state.active_workflows[workflow_id]["status"] = "failed"
        st.session_state.active_workflows[workflow_id]["error"] = str(e)
        st.session_state.workflow_stats["failed"] += 1
        st.error(f"❌ Workflow failed: {str(e)}")

async def execute_search_analysis_workflow(config: Dict[str, Any], status_placeholder, progress_placeholder):
    """Execute search analysis workflow with real-time updates."""
    workflow = SearchAnalysisWorkflow()
    
    # Override log_step to update Streamlit interface
    original_log_step = workflow.log_step
    
    def enhanced_log_step(step: str, status: str, details: str = ""):
        original_log_step(step, status, details)
        
        # Update Streamlit interface
        status_class = "status-success" if status == "success" else "status-error" if status == "error" else "status-warning"
        status_placeholder.markdown(f'<div class="{status_class}">🔄 {step}: {details}</div>', unsafe_allow_html=True)
        
        # Update progress (simplified)
        progress = min(100, len(workflow.execution_log) * 20)
        progress_placeholder.markdown(f"""
        <div class="progress-container">
            <div class="progress-bar" style="width: {progress}%"></div>
        </div>
        <p>Progress: {progress}%</p>
        """, unsafe_allow_html=True)
    
    workflow.log_step = enhanced_log_step
    
    result = await workflow.execute_workflow(
        config["search_query"],
        config["analysis_type"]
    )
    
    return result

async def execute_browser_automation_workflow(config: Dict[str, Any], status_placeholder, progress_placeholder):
    """Execute browser automation workflow with real-time updates."""
    workflow = BrowserAutomationWorkflow()
    
    # Override log_step for real-time updates
    original_log_step = workflow.log_step
    
    def enhanced_log_step(step: str, status: str, details: str = ""):
        original_log_step(step, status, details)
        
        status_class = "status-success" if status == "success" else "status-error" if status == "error" else "status-warning"
        status_placeholder.markdown(f'<div class="{status_class}">🌐 {step}: {details}</div>', unsafe_allow_html=True)
        
        progress = min(100, len(workflow.execution_log) * 15)
        progress_placeholder.markdown(f"""
        <div class="progress-container">
            <div class="progress-bar" style="width: {progress}%"></div>
        </div>
        <p>Progress: {progress}%</p>
        """, unsafe_allow_html=True)
    
    workflow.log_step = enhanced_log_step
    
    result = await workflow.execute_workflow(
        config["target_urls"],
        config["extraction_config"]
    )
    
    return result

async def execute_multi_step_research_workflow(config: Dict[str, Any], status_placeholder, progress_placeholder):
    """Execute multi-step research workflow with real-time updates."""
    workflow = MultiStepResearchWorkflow()
    
    # Override log_step for real-time updates
    original_log_step = workflow.log_step
    
    def enhanced_log_step(step: str, status: str, details: str = ""):
        original_log_step(step, status, details)
        
        status_class = "status-success" if status == "success" else "status-error" if status == "error" else "status-warning"
        status_placeholder.markdown(f'<div class="{status_class}">🔬 {step}: {details}</div>', unsafe_allow_html=True)
        
        progress = min(100, len(workflow.execution_log) * 8)
        progress_placeholder.markdown(f"""
        <div class="progress-container">
            <div class="progress-bar" style="width: {progress}%"></div>
        </div>
        <p>Progress: {progress}%</p>
        """, unsafe_allow_html=True)
    
    workflow.log_step = enhanced_log_step
    
    result = await workflow.execute_research_workflow(
        config["research_topic"],
        config["research_config"]
    )
    
    return result

def render_workflow_results():
    """Render workflow results and analytics."""
    if not st.session_state.workflow_results:
        st.info("No workflow results yet. Execute a workflow to see results here.")
        return
    
    st.header("📊 Workflow Results & Analytics")
    
    # Statistics overview
    stats = st.session_state.workflow_stats
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-box">
            <h3>{stats['total_executed']}</h3>
            <p>Total Workflows</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        success_rate = (stats['successful'] / max(stats['total_executed'], 1)) * 100
        st.markdown(f"""
        <div class="metric-box">
            <h3>{success_rate:.1f}%</h3>
            <p>Success Rate</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        avg_time = stats['total_execution_time'] / max(stats['total_executed'], 1)
        st.markdown(f"""
        <div class="metric-box">
            <h3>{avg_time:.1f}s</h3>
            <p>Avg Execution Time</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-box">
            <h3>{stats['failed']}</h3>
            <p>Failed Workflows</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Workflow history chart
    if st.session_state.workflow_history:
        st.subheader("📈 Execution History")
        
        df = pd.DataFrame(st.session_state.workflow_history)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        fig = px.scatter(
            df, 
            x='timestamp', 
            y='execution_time',
            color='type',
            size='execution_time',
            hover_data=['success'],
            title="Workflow Execution Timeline"
        )
        
        fig.update_layout(
            xaxis_title="Execution Time",
            yaxis_title="Duration (seconds)",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed results
    st.subheader("🔍 Detailed Results")
    
    for workflow_id, result in st.session_state.workflow_results.items():
        with st.expander(f"Workflow: {workflow_id}"):
            if result.get("success", False):
                st.success("✅ Completed Successfully")
                
                # Show key metrics
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Execution Time", f"{result.get('execution_time', 0):.2f}s")
                    
                    if 'analysis' in result:
                        confidence = result['analysis'].get('confidence_score', 0)
                        st.metric("Confidence Score", f"{confidence*100:.1f}%")
                
                with col2:
                    if 'search_results' in result:
                        st.metric("Search Results", result['search_results'].get('results_count', 0))
                    
                    if 'extraction_results' in result:
                        successful = result['extraction_results'].get('successful_extractions', 0)
                        st.metric("Successful Extractions", successful)
                
                # Show insights
                if 'analysis' in result and 'insights' in result['analysis']:
                    st.subheader("Key Insights")
                    for insight in result['analysis']['insights'][:5]:
                        st.write(f"• {insight}")
                
                # Show execution log
                if 'execution_log' in result:
                    with st.expander("Execution Log"):
                        for log_entry in result['execution_log']:
                            status_class = "status-success" if log_entry['status'] == "success" else "status-error"
                            st.markdown(f'<div class="{status_class}">[{log_entry["timestamp"]}] {log_entry["step"]}: {log_entry["details"]}</div>', unsafe_allow_html=True)
            
            else:
                st.error(f"❌ Failed: {result.get('error', 'Unknown error')}")

def main():
    """Main application function."""
    initialize_session_state()
    render_header()
    
    # Navigation
    tab1, tab2, tab3 = st.tabs(["🚀 Execute Workflows", "📊 Results & Analytics", "⚙️ Settings"])
    
    with tab1:
        render_workflow_selector()
        st.divider()
        render_workflow_configuration()
    
    with tab2:
        render_workflow_results()
    
    with tab3:
        st.header("⚙️ Settings")
        st.info("Workflow settings and configuration options will be available here.")
        
        if st.button("Clear All Results"):
            st.session_state.workflow_results = {}
            st.session_state.workflow_history = []
            st.session_state.workflow_stats = {
                "total_executed": 0,
                "successful": 0,
                "failed": 0,
                "total_execution_time": 0
            }
            st.success("All results cleared!")

if __name__ == "__main__":
    main()