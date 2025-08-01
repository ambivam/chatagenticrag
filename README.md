
# Agentic RAG BDD Test Generator

A production-ready Python application that generates BDD (Behavior-Driven Development) test cases using Retrieval-Augmented Generation (RAG) from multiple data sources including FAISS vector store, MySQL database, and JIRA integration.

## 🚀 Features

- **Multi-Source RAG**: Integrates FAISS vector store, MySQL database, and JIRA
- **Two-Stage Processing**: 
  - Stage 1: Query sources and store retrieved info in .md/.txt files
  - Stage 2: Interactive chat for BDD test case generation using Cucumber format
- **Memory-Enabled Chat**: Avoids duplicate test cases and tracks conversation history
- **Streamlit UI**: User-friendly interface with checkboxes for source selection
- **Document Support**: txt, md, json, excel, powerpoint, word, pdf, csv
- **Production Ready**: Comprehensive error handling, logging, and configuration management

## 📋 Requirements

- Python 3.8+
- MySQL 5.7+ (optional)
- JIRA Cloud/Server access (optional)
- 4GB+ RAM recommended for FAISS operations

## 🛠️ Installation

### 1. Clone/Download the Repository

```bash
# If using git
git clone <repository-url>
cd AgenticRAG_BDD

# Or extract the downloaded zip file
unzip AgenticRAG_BDD.zip
cd AgenticRAG_BDD
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configuration Setup

Copy the example environment file and configure your settings:

```bash
cp .env.example .env
```

Edit `.env` file with your configuration:

```env
# Database Configuration
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=your_username
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=agentic_rag_db

# JIRA Configuration
JIRA_SERVER=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your_jira_api_token

# OpenAI Configuration (optional)
OPENAI_API_KEY=your_openai_api_key

# Application Settings
LOG_LEVEL=INFO
MAX_RESULTS_PER_SOURCE=50
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

### 5. Database Setup (Optional)

If using MySQL integration, create the database and tables:

```bash
mysql -u your_username -p
```

```sql
CREATE DATABASE agentic_rag_db;
USE agentic_rag_db;
SOURCE docs/database_schema.sql;
```

### 6. Document Setup (Optional)

Place your documents in the `sample_data/` directory or any directory you prefer. Supported formats:
- PDF files (.pdf)
- Word documents (.docx, .doc)
- Excel spreadsheets (.xlsx, .xls)
- PowerPoint presentations (.pptx, .ppt)
- Text files (.txt, .md)
- JSON files (.json)
- CSV files (.csv)

## 🚀 Quick Start

### 1. Run the Application

```bash
streamlit run ui/app.py
```

The application will open in your browser at `http://localhost:8501`

### 2. Configure Data Sources

In the sidebar, enable the data sources you want to use:
- **FAISS Vector Store**: For document search
- **MySQL Database**: For structured business data
- **JIRA Integration**: For issue tracking data

### 3. Stage 1: Query Data Sources

1. Enter your query (e.g., "user authentication", "payment processing")
2. Click "Execute Query"
3. Review results from enabled sources
4. Proceed to Stage 2

### 4. Stage 2: Generate BDD Test Cases

1. Use the chat interface to request test cases
2. Example prompts:
   - "Generate a test case for user login"
   - "Create a scenario for payment processing"
   - "What data do we have about authentication?"

## 📁 Project Structure

```
AgenticRAG_BDD/
├── app/                    # Core application modules
│   ├── config.py          # Configuration management
│   ├── constants.py       # Application constants
│   └── utils.py           # Utility functions
├── connectors/            # Data source connectors
│   ├── faiss_manager.py   # FAISS vector store manager
│   ├── mysql_connector.py # MySQL database connector
│   └── jira_connector.py  # JIRA API connector
├── rag/                   # RAG processing modules
│   ├── stage1.py          # Stage 1 query processor
│   ├── stage2_chat.py     # Stage 2 chat processor
│   └── memory_store.py    # Memory store for test cases
├── ui/                    # Streamlit user interface
│   └── app.py             # Main UI application
├── docs/                  # Documentation
│   ├── architecture.md    # System architecture
│   └── database_schema.sql # Database schema
├── sample_data/           # Sample documents directory
├── output/                # Generated output files
├── tests/                 # Test files
├── .env.example           # Environment configuration template
├── requirements.txt       # Python dependencies
├── setup.py              # Package setup
└── README.md             # This file
```

## 🔧 Configuration Options

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `MYSQL_HOST` | MySQL server host | localhost | No |
| `MYSQL_PORT` | MySQL server port | 3306 | No |
| `MYSQL_USER` | MySQL username | - | For MySQL |
| `MYSQL_PASSWORD` | MySQL password | - | For MySQL |
| `MYSQL_DATABASE` | MySQL database name | agentic_rag_db | For MySQL |
| `JIRA_SERVER` | JIRA server URL | - | For JIRA |
| `JIRA_EMAIL` | JIRA user email | - | For JIRA |
| `JIRA_API_TOKEN` | JIRA API token | - | For JIRA |
| `OPENAI_API_KEY` | OpenAI API key | - | No |
| `LOG_LEVEL` | Logging level | INFO | No |
| `MAX_RESULTS_PER_SOURCE` | Max results per source | 50 | No |

### YAML Configuration (Alternative)

You can also use a `config.yaml` file:

```yaml
mysql:
  host: localhost
  port: 3306
  user: your_username
  password: your_password
  database: agentic_rag_db

jira:
  server: https://your-domain.atlassian.net
  email: your-email@company.com
  api_token: your_jira_api_token

app:
  log_level: INFO
  max_results_per_source: 50
  chunk_size: 1000
  chunk_overlap: 200
```

## 📊 Usage Examples

### Stage 1: Querying Data Sources

1. **Document Search**: "Find information about user authentication"
2. **Database Query**: "Search for customer payment data"
3. **JIRA Issues**: "Look for bugs related to login functionality"

### Stage 2: BDD Test Case Generation

1. **Basic Test Case**:
   ```
   User: "Generate a test case for user login"
   
   Assistant: Here's a BDD test case based on your requirements:
   
   Feature: User Authentication
   
     Scenario: User logs in with valid credentials
       Given the user is on the login page
       When the user enters valid username and password
       Then the user should be logged in successfully
   ```

2. **Complex Scenario**:
   ```
   User: "Create a test for payment processing with error handling"
   
   Assistant: Feature: Payment Processing
   
     Scenario: Payment processing with invalid card
       Given the user has items in their cart
       And the user is on the payment page
       When the user enters invalid credit card details
       Then the system should display an error message
       And the payment should not be processed
   ```

## 🔍 Troubleshooting

### Common Issues

1. **FAISS Installation Issues**:
   ```bash
   pip install faiss-cpu --no-cache-dir
   ```

2. **MySQL Connection Error**:
   - Check MySQL server is running
   - Verify credentials in `.env` file
   - Ensure database exists

3. **JIRA Authentication Error**:
   - Verify JIRA server URL
   - Check API token is valid
   - Ensure email matches JIRA account

4. **Memory Issues with Large Documents**:
   - Reduce `CHUNK_SIZE` in configuration
   - Process documents in smaller batches
   - Increase system RAM

### Logging

Logs are stored in the `logs/` directory:
- `app.log`: Application logs
- Check logs for detailed error information

### Performance Optimization

1. **FAISS Index**: 
   - Use SSD storage for index files
   - Consider using GPU version for large datasets

2. **MySQL**:
   - Add indexes on frequently queried columns
   - Use connection pooling for high load

3. **Memory Usage**:
   - Adjust chunk size based on available RAM
   - Clean up old sessions regularly

## 🧪 Testing

Run tests using pytest:

```bash
pytest tests/
```

## 📈 Monitoring and Maintenance

### Regular Maintenance

1. **Clean up old sessions**:
   ```python
   from rag.memory_store import MemoryStore
   memory = MemoryStore()
   memory.cleanup_old_sessions(days_old=30)
   ```

2. **Backup important data**:
   - FAISS index files
   - Memory store database
   - Generated test cases

3. **Monitor disk usage**:
   - Output directory
   - Log files
   - FAISS index size

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:

1. Check the troubleshooting section
2. Review logs in the `logs/` directory
3. Create an issue in the repository
4. Contact the development team

## 🔄 Updates and Versions

### Version 1.0.0
- Initial release
- Multi-source RAG implementation
- Two-stage processing
- Streamlit UI
- Memory-enabled chat
- BDD test case generation

### Planned Features
- Enhanced NLP for better intent recognition
- Integration with additional data sources
- Advanced test case templates
- Batch processing capabilities
- API endpoints for programmatic access

---

**Happy Testing! 🧪**
