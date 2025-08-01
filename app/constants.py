
"""
Constants for Agentic RAG BDD Test Generator
"""

# Application Information
APP_NAME = "Agentic RAG BDD Test Generator"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Generate BDD test cases using RAG from multiple data sources"

# File Extensions
SUPPORTED_DOCUMENT_EXTENSIONS = {
    '.pdf': 'PDF Document',
    '.docx': 'Word Document',
    '.doc': 'Word Document (Legacy)',
    '.xlsx': 'Excel Spreadsheet',
    '.xls': 'Excel Spreadsheet (Legacy)',
    '.pptx': 'PowerPoint Presentation',
    '.ppt': 'PowerPoint Presentation (Legacy)',
    '.txt': 'Text File',
    '.md': 'Markdown File',
    '.json': 'JSON File',
    '.csv': 'CSV File'
}

# Default Configuration Values
DEFAULT_CONFIG = {
    'chunk_size': 1000,
    'chunk_overlap': 200,
    'max_results_per_source': 50,
    'similarity_threshold': 0.3,
    'log_level': 'INFO',
    'output_dir': 'output',
    'faiss_index_path': 'faiss_index',
    'memory_db_path': 'memory_store.db'
}

# Database Schema
DATABASE_TABLES = {
    'query_logs': '''
        CREATE TABLE IF NOT EXISTS query_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            query_text TEXT NOT NULL,
            sources_used JSON,
            results_count INT DEFAULT 0,
            stage VARCHAR(50) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_session_id (session_id),
            INDEX idx_stage (stage),
            INDEX idx_created_at (created_at)
        )
    ''',
    'test_case_logs': '''
        CREATE TABLE IF NOT EXISTS test_case_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(255) NOT NULL,
            test_case_content TEXT NOT NULL,
            sources_used JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_session_id (session_id),
            INDEX idx_created_at (created_at)
        )
    '''
}

# BDD Template Patterns
BDD_TEMPLATES = {
    'basic_scenario': '''Feature: {feature_name}

  Scenario: {scenario_name}
    Given {given_step}
    When {when_step}
    Then {then_step}''',
    
    'scenario_outline': '''Feature: {feature_name}

  Scenario Outline: {scenario_name}
    Given {given_step}
    When {when_step}
    Then {then_step}
    
    Examples:
      | parameter1 | parameter2 | expected_result |
      | value1     | value2     | result1         |
      | value3     | value4     | result2         |''',
    
    'background_scenario': '''Feature: {feature_name}

  Background:
    Given {background_step}
    
  Scenario: {scenario_name}
    Given {given_step}
    When {when_step}
    Then {then_step}'''
}

# Common BDD Keywords
BDD_KEYWORDS = {
    'given': ['given', 'and', 'but'],
    'when': ['when', 'and', 'but'],
    'then': ['then', 'and', 'but'],
    'scenario': ['scenario', 'scenario outline'],
    'feature': ['feature'],
    'background': ['background'],
    'examples': ['examples', 'scenarios']
}

# Intent Classification Patterns
INTENT_PATTERNS = {
    'generate_test_case': [
        r'generate.*test.*case',
        r'create.*scenario',
        r'write.*test',
        r'bdd.*test',
        r'cucumber.*scenario',
        r'test.*for.*',
        r'scenario.*for.*'
    ],
    'provide_summary': [
        r'summary',
        r'summarize',
        r'overview',
        r'recap',
        r'what.*have.*we',
        r'show.*me.*all'
    ],
    'provide_information': [
        r'what.*is',
        r'how.*does',
        r'explain',
        r'describe',
        r'tell.*me.*about',
        r'information.*about',
        r'details.*about'
    ],
    'modify_test_case': [
        r'modify.*test',
        r'change.*scenario',
        r'update.*test',
        r'edit.*test',
        r'improve.*test'
    ]
}

# Error Messages
ERROR_MESSAGES = {
    'no_config': "Configuration not found. Please check your .env file or config.yaml.",
    'no_connection': "Failed to connect to {service}. Please check your configuration.",
    'no_results': "No results found for your query. Try different search terms or check your data sources.",
    'invalid_query': "Please provide a valid query.",
    'session_not_found': "Session not found. Please start a new session.",
    'processing_error': "An error occurred while processing your request. Please try again."
}

# Success Messages
SUCCESS_MESSAGES = {
    'query_completed': "Query completed successfully! Found {count} results from {sources} sources.",
    'test_case_generated': "BDD test case generated successfully!",
    'session_started': "New session started successfully.",
    'data_loaded': "Data loaded successfully from {source}."
}

# UI Constants
UI_CONSTANTS = {
    'page_title': "Agentic RAG BDD Test Generator",
    'page_icon': "🧪",
    'sidebar_title': "Configuration",
    'stage1_title': "🔍 Stage 1: Query Data Sources",
    'stage2_title': "💬 Stage 2: BDD Test Case Generation",
    'dashboard_title': "📊 Dashboard",
    'max_chat_history': 100,
    'max_display_results': 10
}

# File Paths
DEFAULT_PATHS = {
    'output_dir': 'output',
    'logs_dir': 'logs',
    'faiss_index': 'faiss_index',
    'sample_data': 'sample_data',
    'memory_db': 'memory_store.db',
    'config_file': 'config.yaml',
    'env_file': '.env'
}

# API Limits
API_LIMITS = {
    'max_query_length': 1000,
    'max_results_per_source': 100,
    'max_file_size_mb': 50,
    'max_chat_message_length': 2000,
    'session_timeout_hours': 24
}

# Logging Configuration
LOG_CONFIG = {
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S',
    'max_file_size': '10MB',
    'backup_count': 5
}
