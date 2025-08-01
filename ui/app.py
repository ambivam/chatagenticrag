
"""
Streamlit UI for Agentic RAG BDD Test Generator
Main application interface with two-stage processing
"""

import streamlit as st
import os
import sys
from pathlib import Path
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config import load_config
from rag.stage1 import Stage1Processor
from rag.stage2_chat import Stage2ChatProcessor
from connectors.faiss_manager import FAISSManager
from connectors.mysql_connector import MySQLConnector
from connectors.jira_connector import JIRAConnector

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Agentic RAG BDD Test Generator",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stage-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #ff7f0e;
        margin: 1rem 0;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'config' not in st.session_state:
        st.session_state.config = None
    if 'stage1_processor' not in st.session_state:
        st.session_state.stage1_processor = None
    if 'stage2_processor' not in st.session_state:
        st.session_state.stage2_processor = None
    if 'current_stage1_session' not in st.session_state:
        st.session_state.current_stage1_session = None
    if 'current_stage2_session' not in st.session_state:
        st.session_state.current_stage2_session = None
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []


def load_application_config():
    """Load application configuration"""
    try:
        config = load_config()
        st.session_state.config = config
        return True
    except Exception as e:
        st.error(f"Failed to load configuration: {e}")
        return False


def initialize_processors():
    """Initialize Stage 1 and Stage 2 processors"""
    try:
        if not st.session_state.stage1_processor:
            st.session_state.stage1_processor = Stage1Processor()
        
        if not st.session_state.stage2_processor:
            st.session_state.stage2_processor = Stage2ChatProcessor()
        
        return True
    except Exception as e:
        st.error(f"Failed to initialize processors: {e}")
        return False


def render_sidebar():
    """Render sidebar with configuration and source selection"""
    st.sidebar.markdown("## 🔧 Configuration")
    
    # Data source selection
    st.sidebar.markdown("### Data Sources")
    
    enable_faiss = st.sidebar.checkbox(
        "📄 FAISS Vector Store",
        value=True,
        help="Enable document search (PDF, Word, Excel, etc.)"
    )
    
    enable_mysql = st.sidebar.checkbox(
        "🗄️ MySQL Database",
        value=st.session_state.config and st.session_state.config.get('mysql', {}).get('host'),
        help="Enable structured business data search"
    )
    
    enable_jira = st.sidebar.checkbox(
        "🎫 JIRA Integration",
        value=st.session_state.config and st.session_state.config.get('jira', {}).get('server'),
        help="Enable JIRA issue search"
    )
    
    # Advanced settings
    st.sidebar.markdown("### Advanced Settings")
    
    max_results = st.sidebar.slider(
        "Max Results per Source",
        min_value=5,
        max_value=100,
        value=20,
        help="Maximum number of results to retrieve from each source"
    )
    
    # Connection status
    st.sidebar.markdown("### Connection Status")
    
    if enable_faiss:
        try:
            faiss_manager = FAISSManager()
            stats = faiss_manager.get_stats()
            st.sidebar.success(f"✅ FAISS: {stats['total_chunks']} chunks")
        except Exception as e:
            st.sidebar.error(f"❌ FAISS: {str(e)[:50]}...")
    
    if enable_mysql and st.session_state.config:
        try:
            mysql_config = st.session_state.config.get('mysql', {})
            if mysql_config.get('host'):
                mysql_conn = MySQLConnector(**mysql_config)
                if mysql_conn.is_connected():
                    tables = mysql_conn.get_all_tables()
                    st.sidebar.success(f"✅ MySQL: {len(tables)} tables")
                else:
                    st.sidebar.error("❌ MySQL: Connection failed")
        except Exception as e:
            st.sidebar.error(f"❌ MySQL: {str(e)[:50]}...")
    
    if enable_jira and st.session_state.config:
        try:
            jira_config = st.session_state.config.get('jira', {})
            if jira_config.get('server'):
                jira_conn = JIRAConnector(**jira_config)
                if jira_conn.is_connected():
                    projects = jira_conn.get_projects()
                    st.sidebar.success(f"✅ JIRA: {len(projects)} projects")
                else:
                    st.sidebar.error("❌ JIRA: Connection failed")
        except Exception as e:
            st.sidebar.error(f"❌ JIRA: {str(e)[:50]}...")
    
    return {
        'enable_faiss': enable_faiss,
        'enable_mysql': enable_mysql,
        'enable_jira': enable_jira,
        'max_results': max_results
    }


def render_stage1():
    """Render Stage 1 - Query Sources"""
    st.markdown('<div class="stage-header">🔍 Stage 1: Query Data Sources</div>', unsafe_allow_html=True)
    
    # Get sidebar settings
    settings = render_sidebar()
    
    # Query input
    query = st.text_area(
        "Enter your query:",
        placeholder="e.g., user authentication, payment processing, data validation",
        height=100,
        help="Describe what you want to find information about"
    )
    
    # Source selection summary
    enabled_sources = []
    if settings['enable_faiss']:
        enabled_sources.append('faiss')
    if settings['enable_mysql']:
        enabled_sources.append('mysql')
    if settings['enable_jira']:
        enabled_sources.append('jira')
    
    if enabled_sources:
        st.info(f"**Enabled Sources:** {', '.join([s.upper() for s in enabled_sources])}")
    else:
        st.warning("⚠️ No data sources enabled. Please enable at least one source in the sidebar.")
        return
    
    # Query button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🚀 Execute Query", type="primary", use_container_width=True):
            if not query.strip():
                st.error("Please enter a query.")
                return
            
            execute_stage1_query(query, enabled_sources, settings['max_results'])
    
    # Display previous sessions
    render_stage1_history()


def execute_stage1_query(query: str, enabled_sources: List[str], max_results: int):
    """Execute Stage 1 query"""
    with st.spinner("🔍 Querying data sources..."):
        try:
            # Initialize connectors
            config = st.session_state.config or {}
            connector_config = {
                'enable_faiss': 'faiss' in enabled_sources,
                'enable_mysql': 'mysql' in enabled_sources,
                'enable_jira': 'jira' in enabled_sources,
                'faiss': config.get('faiss', {}),
                'mysql': config.get('mysql', {}),
                'jira': config.get('jira', {})
            }
            
            st.session_state.stage1_processor.initialize_connectors(connector_config)
            
            # Execute query
            results = st.session_state.stage1_processor.process_query(
                query=query,
                enabled_sources=enabled_sources,
                max_results_per_source=max_results
            )
            
            st.session_state.current_stage1_session = results['session_id']
            
            # Display results
            display_stage1_results(results)
            
        except Exception as e:
            st.error(f"Error executing query: {e}")
            logger.error(f"Stage 1 query error: {e}")


def display_stage1_results(results: Dict[str, Any]):
    """Display Stage 1 query results"""
    st.markdown('<div class="success-box">✅ Query completed successfully!</div>', unsafe_allow_html=True)
    
    # Summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Session ID", results['session_id'])
    with col2:
        st.metric("Total Results", results['total_results'])
    with col3:
        st.metric("Sources Used", len(results['results_by_source']))
    
    # Results by source
    st.markdown("### 📊 Results by Source")
    
    for source, source_results in results['results_by_source'].items():
        with st.expander(f"{source.upper()} Results ({source_results.get('total_count', 0)} items)"):
            if source_results['success']:
                if source_results['results']:
                    # Display first few results
                    for i, result in enumerate(source_results['results'][:3], 1):
                        st.markdown(f"**Result {i}:**")
                        if source == 'faiss':
                            st.text(f"Source: {result['source']}")
                            st.text(f"Score: {result['score']:.3f}")
                            st.text_area("Content:", result['text'], height=100, key=f"faiss_{i}")
                        elif source == 'mysql':
                            st.text(f"Table: {result['table']}")
                            st.text_area("Data:", result['text'], height=100, key=f"mysql_{i}")
                        elif source == 'jira':
                            st.text(f"Issue: {result['key']} - {result['summary']}")
                            st.text(f"Status: {result['status']} | Priority: {result['priority']}")
                            if result['description']:
                                st.text_area("Description:", result['description'][:500] + "...", height=100, key=f"jira_{i}")
                        st.markdown("---")
                    
                    if len(source_results['results']) > 3:
                        st.info(f"... and {len(source_results['results']) - 3} more results")
                else:
                    st.warning(f"No results found in {source.upper()}")
            else:
                st.error(f"Error querying {source.upper()}: {source_results.get('error', 'Unknown error')}")
    
    # Output files
    if results['output_files']:
        st.markdown("### 📁 Generated Files")
        for file_path in results['output_files']:
            file_name = Path(file_path).name
            st.text(f"📄 {file_name}")
    
    # Proceed to Stage 2 button
    st.markdown("### ➡️ Next Step")
    if st.button("Continue to Stage 2 - Chat Interface", type="primary"):
        st.session_state.current_stage = 'stage2'
        st.rerun()


def render_stage1_history():
    """Render Stage 1 session history"""
    if st.session_state.stage1_processor:
        sessions = st.session_state.stage1_processor.list_sessions()
        
        if sessions:
            st.markdown("### 📚 Previous Sessions")
            
            for session in sessions[:5]:  # Show last 5 sessions
                with st.expander(f"Session: {session['query'][:50]}... ({session['started_at'][:10]})"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.text(f"Session ID: {session['session_id']}")
                        st.text(f"Total Results: {session['total_results']}")
                    with col2:
                        st.text(f"Sources: {', '.join(session['sources'])}")
                        if st.button(f"Use for Stage 2", key=f"use_{session['session_id']}"):
                            st.session_state.current_stage1_session = session['session_id']
                            st.session_state.current_stage = 'stage2'
                            st.rerun()


def render_stage2():
    """Render Stage 2 - Interactive Chat"""
    st.markdown('<div class="stage-header">💬 Stage 2: BDD Test Case Generation</div>', unsafe_allow_html=True)
    
    # Check if we have a Stage 1 session
    if not st.session_state.current_stage1_session:
        st.warning("⚠️ Please complete Stage 1 first or select a previous session.")
        if st.button("← Back to Stage 1"):
            st.session_state.current_stage = 'stage1'
            st.rerun()
        return
    
    # Initialize Stage 2 session if needed
    if not st.session_state.current_stage2_session:
        try:
            session_id = st.session_state.stage2_processor.start_chat_session(
                st.session_state.current_stage1_session
            )
            st.session_state.current_stage2_session = session_id
            st.session_state.chat_history = []
            
            # Set MySQL connector for logging
            if st.session_state.config and st.session_state.config.get('mysql'):
                try:
                    mysql_config = st.session_state.config['mysql']
                    st.session_state.stage2_processor.mysql_connector = MySQLConnector(**mysql_config)
                except Exception as e:
                    logger.warning(f"Could not initialize MySQL for Stage 2: {e}")
            
        except Exception as e:
            st.error(f"Failed to initialize chat session: {e}")
            return
    
    # Display session info
    st.info(f"**Chat Session:** {st.session_state.current_stage2_session}")
    st.info(f"**Based on Stage 1 Session:** {st.session_state.current_stage1_session}")
    
    # Chat interface
    render_chat_interface()
    
    # Chat input
    render_chat_input()
    
    # Session management
    render_stage2_controls()


def render_chat_interface():
    """Render chat interface with conversation history"""
    st.markdown("### 💬 Conversation")
    
    # Display chat history
    chat_container = st.container()
    
    with chat_container:
        if not st.session_state.chat_history:
            st.markdown("""
            <div class="info-box">
            👋 Welcome to the BDD Test Case Generator!
            
            I can help you create Cucumber BDD test cases based on the data retrieved in Stage 1.
            
            **What you can ask:**
            - "Generate a test case for user login"
            - "Create a scenario for payment processing"
            - "What data do we have about authentication?"
            - "Summarize the available information"
            
            Just type your request below!
            </div>
            """, unsafe_allow_html=True)
        
        for i, message in enumerate(st.session_state.chat_history):
            if message['role'] == 'user':
                st.markdown(f"**🧑 You:** {message['content']}")
            else:
                st.markdown(f"**🤖 Assistant:** {message['content']}")
            
            if i < len(st.session_state.chat_history) - 1:
                st.markdown("---")


def render_chat_input():
    """Render chat input area"""
    st.markdown("### ✍️ Your Message")
    
    # Chat input
    user_input = st.text_area(
        "Type your message:",
        placeholder="e.g., Generate a test case for user authentication",
        height=100,
        key="chat_input"
    )
    
    # Send button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("📤 Send Message", type="primary", use_container_width=True):
            if user_input.strip():
                process_chat_message(user_input.strip())
                st.rerun()


def process_chat_message(message: str):
    """Process chat message and get response"""
    try:
        # Add user message to history
        st.session_state.chat_history.append({
            'role': 'user',
            'content': message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Process message
        with st.spinner("🤖 Generating response..."):
            response = st.session_state.stage2_processor.process_chat_message(message)
        
        if response['success']:
            # Add assistant response to history
            st.session_state.chat_history.append({
                'role': 'assistant',
                'content': response['response'],
                'timestamp': datetime.now().isoformat(),
                'intent': response.get('intent', 'unknown')
            })
        else:
            st.error(f"Error processing message: {response.get('error', 'Unknown error')}")
    
    except Exception as e:
        st.error(f"Error processing chat message: {e}")
        logger.error(f"Chat processing error: {e}")


def render_stage2_controls():
    """Render Stage 2 control buttons"""
    st.markdown("### 🎛️ Session Controls")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔄 New Chat Session"):
            st.session_state.current_stage2_session = None
            st.session_state.chat_history = []
            st.rerun()
    
    with col2:
        if st.button("📁 View Generated Files"):
            if st.session_state.stage2_processor:
                files = st.session_state.stage2_processor.get_session_files()
                if files:
                    st.success(f"Generated {len(files)} files:")
                    for file_path in files:
                        st.text(f"📄 {Path(file_path).name}")
                else:
                    st.info("No files generated yet.")
    
    with col3:
        if st.button("📊 Memory Statistics"):
            if st.session_state.stage2_processor:
                stats = st.session_state.stage2_processor.memory_store.get_statistics()
                st.json(stats)
    
    with col4:
        if st.button("← Back to Stage 1"):
            st.session_state.current_stage = 'stage1'
            st.rerun()


def render_main_navigation():
    """Render main navigation tabs"""
    tab1, tab2, tab3 = st.tabs(["🔍 Stage 1: Query Sources", "💬 Stage 2: Generate Tests", "📊 Dashboard"])
    
    with tab1:
        render_stage1()
    
    with tab2:
        render_stage2()
    
    with tab3:
        render_dashboard()


def render_dashboard():
    """Render application dashboard"""
    st.markdown('<div class="stage-header">📊 Dashboard</div>', unsafe_allow_html=True)
    
    # System status
    st.markdown("### 🔧 System Status")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**FAISS Vector Store**")
        try:
            faiss_manager = FAISSManager()
            stats = faiss_manager.get_stats()
            st.success(f"✅ Active")
            st.metric("Documents", stats['total_documents'])
            st.metric("Chunks", stats['total_chunks'])
        except Exception as e:
            st.error(f"❌ Error: {str(e)[:50]}...")
    
    with col2:
        st.markdown("**MySQL Database**")
        if st.session_state.config and st.session_state.config.get('mysql'):
            try:
                mysql_config = st.session_state.config['mysql']
                mysql_conn = MySQLConnector(**mysql_config)
                if mysql_conn.is_connected():
                    st.success("✅ Connected")
                    tables = mysql_conn.get_all_tables()
                    st.metric("Tables", len(tables))
                else:
                    st.error("❌ Connection failed")
            except Exception as e:
                st.error(f"❌ Error: {str(e)[:50]}...")
        else:
            st.warning("⚠️ Not configured")
    
    with col3:
        st.markdown("**JIRA Integration**")
        if st.session_state.config and st.session_state.config.get('jira'):
            try:
                jira_config = st.session_state.config['jira']
                jira_conn = JIRAConnector(**jira_config)
                if jira_conn.is_connected():
                    st.success("✅ Connected")
                    projects = jira_conn.get_projects()
                    st.metric("Projects", len(projects))
                else:
                    st.error("❌ Connection failed")
            except Exception as e:
                st.error(f"❌ Error: {str(e)[:50]}...")
        else:
            st.warning("⚠️ Not configured")
    
    # Recent activity
    st.markdown("### 📈 Recent Activity")
    
    if st.session_state.stage1_processor:
        sessions = st.session_state.stage1_processor.list_sessions()
        if sessions:
            st.markdown("**Recent Stage 1 Sessions:**")
            for session in sessions[:5]:
                st.text(f"• {session['query'][:60]}... ({session['total_results']} results)")
        else:
            st.info("No Stage 1 sessions yet.")
    
    # Memory store statistics
    if st.session_state.stage2_processor:
        st.markdown("### 🧠 Memory Store Statistics")
        stats = st.session_state.stage2_processor.memory_store.get_statistics()
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Test Cases", stats['total_test_cases'])
        with col2:
            st.metric("Active Sessions", len(stats['top_sessions']))
        
        if stats['recent_activity']:
            st.markdown("**Recent Test Case Generation:**")
            st.bar_chart({item['date']: item['count'] for item in stats['recent_activity']})


def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()
    
    # Header
    st.markdown('<div class="main-header">🧪 Agentic RAG BDD Test Generator</div>', unsafe_allow_html=True)
    
    # Load configuration
    if not st.session_state.config:
        if not load_application_config():
            st.error("Failed to load configuration. Please check your .env file.")
            st.stop()
    
    # Initialize processors
    if not initialize_processors():
        st.error("Failed to initialize processors.")
        st.stop()
    
    # Main navigation
    render_main_navigation()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "**Agentic RAG BDD Test Generator** | "
        "Built with Streamlit, LangChain, FAISS, MySQL, and JIRA | "
        f"Session: {st.session_state.get('current_stage1_session', 'None')}"
    )


if __name__ == "__main__":
    main()
