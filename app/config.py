
"""
Configuration Management for Agentic RAG BDD Test Generator
Handles environment variables and configuration loading
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def load_config(config_file: Optional[str] = None) -> Dict[str, Any]:
    """Load configuration from environment variables and config file"""
    
    # Load environment variables from .env file
    env_file = Path('.env')
    if env_file.exists():
        load_dotenv(env_file)
        logger.info("Loaded environment variables from .env file")
    
    # Load from config.yaml if provided
    config_data = {}
    if config_file:
        config_path = Path(config_file)
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    config_data = yaml.safe_load(f) or {}
                logger.info(f"Loaded configuration from {config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config file {config_file}: {e}")
    
    # Build configuration dictionary
    config = {
        # MySQL Configuration
        'mysql': {
            'host': os.getenv('MYSQL_HOST', config_data.get('mysql', {}).get('host', 'localhost')),
            'port': int(os.getenv('MYSQL_PORT', config_data.get('mysql', {}).get('port', 3306))),
            'user': os.getenv('MYSQL_USER', config_data.get('mysql', {}).get('user', '')),
            'password': os.getenv('MYSQL_PASSWORD', config_data.get('mysql', {}).get('password', '')),
            'database': os.getenv('MYSQL_DATABASE', config_data.get('mysql', {}).get('database', 'agentic_rag_db'))
        },
        
        # JIRA Configuration
        'jira': {
            'server': os.getenv('JIRA_SERVER', config_data.get('jira', {}).get('server', '')),
            'email': os.getenv('JIRA_EMAIL', config_data.get('jira', {}).get('email', '')),
            'api_token': os.getenv('JIRA_API_TOKEN', config_data.get('jira', {}).get('api_token', ''))
        },
        
        # FAISS Configuration
        'faiss': {
            'index_path': os.getenv('FAISS_INDEX_PATH', config_data.get('faiss', {}).get('index_path', 'faiss_index')),
            'model_name': os.getenv('FAISS_MODEL_NAME', config_data.get('faiss', {}).get('model_name', 'all-MiniLM-L6-v2'))
        },
        
        # OpenAI Configuration (optional)
        'openai': {
            'api_key': os.getenv('OPENAI_API_KEY', config_data.get('openai', {}).get('api_key', ''))
        },
        
        # Application Settings
        'app': {
            'log_level': os.getenv('LOG_LEVEL', config_data.get('app', {}).get('log_level', 'INFO')),
            'max_results_per_source': int(os.getenv('MAX_RESULTS_PER_SOURCE', 
                                                  config_data.get('app', {}).get('max_results_per_source', 50))),
            'chunk_size': int(os.getenv('CHUNK_SIZE', config_data.get('app', {}).get('chunk_size', 1000))),
            'chunk_overlap': int(os.getenv('CHUNK_OVERLAP', config_data.get('app', {}).get('chunk_overlap', 200))),
            'output_dir': os.getenv('OUTPUT_DIR', config_data.get('app', {}).get('output_dir', 'output')),
            'memory_db_path': os.getenv('MEMORY_DB_PATH', config_data.get('app', {}).get('memory_db_path', 'memory_store.db'))
        }
    }
    
    # Validate required configurations
    validate_config(config)
    
    return config


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate configuration and warn about missing required fields"""
    warnings = []
    
    # Check MySQL configuration
    mysql_config = config.get('mysql', {})
    if not mysql_config.get('user') or not mysql_config.get('password'):
        warnings.append("MySQL credentials not configured - MySQL integration will be disabled")
    
    # Check JIRA configuration
    jira_config = config.get('jira', {})
    if not jira_config.get('server') or not jira_config.get('email') or not jira_config.get('api_token'):
        warnings.append("JIRA credentials not configured - JIRA integration will be disabled")
    
    # Log warnings
    for warning in warnings:
        logger.warning(warning)
    
    return len(warnings) == 0


def get_database_url(config: Dict[str, Any]) -> str:
    """Get database URL for SQLAlchemy or other ORM"""
    mysql_config = config.get('mysql', {})
    return (f"mysql+pymysql://{mysql_config['user']}:{mysql_config['password']}"
            f"@{mysql_config['host']}:{mysql_config['port']}/{mysql_config['database']}")


def setup_logging(config: Dict[str, Any]):
    """Setup logging configuration"""
    log_level = config.get('app', {}).get('log_level', 'INFO')
    
    # Create logs directory
    logs_dir = Path('logs')
    logs_dir.mkdir(exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(logs_dir / 'app.log'),
            logging.StreamHandler()
        ]
    )
    
    logger.info(f"Logging configured with level: {log_level}")


def create_directories(config: Dict[str, Any]):
    """Create necessary directories"""
    directories = [
        config.get('app', {}).get('output_dir', 'output'),
        config.get('faiss', {}).get('index_path', 'faiss_index'),
        'logs',
        'sample_data'
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        logger.debug(f"Created directory: {directory}")


def save_config_template(file_path: str = "config.yaml.example"):
    """Save a configuration template file"""
    template = {
        'mysql': {
            'host': 'localhost',
            'port': 3306,
            'user': 'your_username',
            'password': 'your_password',
            'database': 'agentic_rag_db'
        },
        'jira': {
            'server': 'https://your-domain.atlassian.net',
            'email': 'your-email@company.com',
            'api_token': 'your_jira_api_token'
        },
        'faiss': {
            'index_path': 'faiss_index',
            'model_name': 'all-MiniLM-L6-v2'
        },
        'openai': {
            'api_key': 'your_openai_api_key'
        },
        'app': {
            'log_level': 'INFO',
            'max_results_per_source': 50,
            'chunk_size': 1000,
            'chunk_overlap': 200,
            'output_dir': 'output',
            'memory_db_path': 'memory_store.db'
        }
    }
    
    with open(file_path, 'w') as f:
        yaml.dump(template, f, default_flow_style=False, indent=2)
    
    logger.info(f"Configuration template saved to {file_path}")


def get_config_summary(config: Dict[str, Any]) -> Dict[str, str]:
    """Get a summary of current configuration for display"""
    summary = {}
    
    # MySQL status
    mysql_config = config.get('mysql', {})
    if mysql_config.get('user') and mysql_config.get('password'):
        summary['MySQL'] = f"✅ Configured ({mysql_config['host']}:{mysql_config['port']})"
    else:
        summary['MySQL'] = "❌ Not configured"
    
    # JIRA status
    jira_config = config.get('jira', {})
    if jira_config.get('server') and jira_config.get('api_token'):
        summary['JIRA'] = f"✅ Configured ({jira_config['server']})"
    else:
        summary['JIRA'] = "❌ Not configured"
    
    # FAISS status
    faiss_config = config.get('faiss', {})
    summary['FAISS'] = f"✅ Configured ({faiss_config.get('model_name', 'default')})"
    
    # OpenAI status
    openai_config = config.get('openai', {})
    if openai_config.get('api_key'):
        summary['OpenAI'] = "✅ Configured"
    else:
        summary['OpenAI'] = "❌ Not configured (optional)"
    
    return summary
