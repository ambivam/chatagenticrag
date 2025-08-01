
# System Architecture

## Overview

The Agentic RAG BDD Test Generator is a sophisticated system that combines Retrieval-Augmented Generation (RAG) with multiple data sources to generate high-quality BDD (Behavior-Driven Development) test cases. The system follows a two-stage architecture with memory-enabled processing.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit UI Layer                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   Stage 1   │  │   Stage 2   │  │      Dashboard          │  │
│  │   Query     │  │    Chat     │  │    & Monitoring         │  │
│  │ Interface   │  │ Interface   │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Application Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   Stage 1   │  │   Stage 2   │  │      Memory Store       │  │
│  │ Processor   │  │    Chat     │  │    (SQLite + Cache)     │  │
│  │             │  │ Processor   │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Data Connector Layer                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │    FAISS    │  │    MySQL    │  │         JIRA            │  │
│  │   Manager   │  │ Connector   │  │      Connector          │  │
│  │             │  │             │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Data Sources                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Documents   │  │  Business   │  │      Issue Tracking     │  │
│  │(PDF, Word,  │  │    Data     │  │       (JIRA)            │  │
│  │Excel, etc.) │  │  (MySQL)    │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. User Interface Layer (Streamlit)

**Purpose**: Provides an intuitive web-based interface for users to interact with the system.

**Components**:
- **Stage 1 Interface**: Query input, source selection, results display
- **Stage 2 Interface**: Chat interface for BDD test case generation
- **Dashboard**: System monitoring, statistics, and configuration
- **Sidebar**: Configuration controls and connection status

**Key Features**:
- Real-time source status indicators
- Interactive checkboxes for source selection
- Progress indicators for long-running operations
- Error handling and user feedback

### 2. Application Processing Layer

#### Stage 1 Processor
**Purpose**: Orchestrates querying across multiple data sources and stores results.

**Workflow**:
1. Receives user query and enabled sources
2. Initializes appropriate connectors
3. Executes parallel queries across sources
4. Aggregates and formats results
5. Stores results in markdown/text files
6. Logs session information

**Key Features**:
- Parallel processing of multiple sources
- Configurable result limits per source
- Session management and tracking
- Error handling and fallback mechanisms

#### Stage 2 Chat Processor
**Purpose**: Provides interactive chat interface for BDD test case generation.

**Workflow**:
1. Loads Stage 1 results as context
2. Analyzes user intent from chat messages
3. Retrieves relevant context based on requirements
4. Checks for duplicate test cases in memory
5. Generates BDD test cases using templates
6. Stores generated test cases in memory

**Key Features**:
- Intent classification (test generation, information, summary)
- Memory-enabled duplicate detection
- Context-aware test case generation
- Conversation history management

#### Memory Store
**Purpose**: Manages test case storage and retrieval to avoid duplicates.

**Implementation**: SQLite database with the following tables:
- `test_cases`: Stores generated test cases with metadata
- `requirements_index`: Enables similarity search
- `sessions`: Tracks session information

**Key Features**:
- Hash-based duplicate detection
- Similarity search using requirement matching
- Session-based organization
- Automatic cleanup of old data

### 3. Data Connector Layer

#### FAISS Manager
**Purpose**: Manages document processing and vector similarity search.

**Capabilities**:
- **Document Processing**: Supports PDF, Word, Excel, PowerPoint, text, JSON, CSV
- **Text Chunking**: Intelligent text splitting with overlap
- **Embedding Generation**: Uses sentence-transformers for embeddings
- **Vector Search**: FAISS-based similarity search
- **Index Management**: Persistent storage and loading

**Workflow**:
1. Process documents into text chunks
2. Generate embeddings using sentence-transformers
3. Store in FAISS index with metadata
4. Perform similarity search for queries
5. Return ranked results with scores

#### MySQL Connector
**Purpose**: Interfaces with MySQL database for structured business data.

**Capabilities**:
- **Dynamic Schema Discovery**: Automatically detects table structures
- **Text Search**: Searches across text columns in all tables
- **Connection Management**: Handles connection pooling and reconnection
- **Query Logging**: Tracks queries and results for analytics

**Workflow**:
1. Discover database schema and text columns
2. Build dynamic search queries across tables
3. Execute searches with keyword matching
4. Format results for RAG processing
5. Log query sessions for tracking

#### JIRA Connector
**Purpose**: Retrieves and processes JIRA issues for context.

**Capabilities**:
- **JQL Support**: Advanced JIRA Query Language support
- **Issue Processing**: Extracts titles, descriptions, comments
- **Project Discovery**: Lists available projects and issue types
- **Text Search**: Searches across issue summaries and descriptions

**Workflow**:
1. Authenticate with JIRA API
2. Build JQL queries from search terms
3. Retrieve issues with full details
4. Process and format for RAG context
5. Handle pagination and rate limiting

### 4. Data Sources

#### Document Store (FAISS)
- **Types**: PDF, Word, Excel, PowerPoint, Text, JSON, CSV
- **Processing**: Text extraction, chunking, embedding generation
- **Storage**: Vector embeddings with metadata
- **Search**: Semantic similarity search

#### Business Database (MySQL)
- **Structure**: Relational tables with business data
- **Access**: SQL queries across multiple tables
- **Search**: Text-based search across columns
- **Logging**: Query and result tracking

#### Issue Tracking (JIRA)
- **Content**: Issues, descriptions, comments, metadata
- **Access**: REST API with authentication
- **Search**: JQL-based querying
- **Processing**: Text extraction and formatting

## Data Flow

### Stage 1: Query Processing Flow

```
User Query → Source Selection → Connector Initialization
     ↓
Parallel Query Execution:
├── FAISS: Semantic Search
├── MySQL: Text Search across Tables  
└── JIRA: JQL-based Issue Search
     ↓
Result Aggregation → Formatting → File Storage
     ↓
Session Logging → User Feedback
```

### Stage 2: Chat Processing Flow

```
User Message → Intent Analysis → Context Retrieval
     ↓
Requirement Extraction → Similarity Check (Memory Store)
     ↓
Duplicate Found? → Yes: Show Similar Cases
     ↓ No
BDD Generation → Template Application → Test Case Creation
     ↓
Memory Storage → Response Generation → User Display
```

## Security Considerations

### Authentication & Authorization
- **JIRA**: API token-based authentication
- **MySQL**: Username/password authentication
- **Environment Variables**: Secure credential storage

### Data Protection
- **Sensitive Data Masking**: Automatic detection and masking
- **Connection Security**: SSL/TLS for database connections
- **Local Storage**: All processing done locally

### Input Validation
- **Query Sanitization**: SQL injection prevention
- **File Type Validation**: Restricted file type processing
- **Size Limits**: Maximum file and query size limits

## Performance Optimization

### Caching Strategy
- **FAISS Index**: Persistent vector index storage
- **Memory Store**: SQLite-based caching
- **Session Data**: In-memory session management

### Parallel Processing
- **Multi-source Queries**: Concurrent execution
- **Document Processing**: Batch processing capabilities
- **Connection Pooling**: Efficient database connections

### Resource Management
- **Memory Usage**: Configurable chunk sizes
- **Disk Usage**: Automatic cleanup of old files
- **Connection Limits**: Managed database connections

## Scalability Considerations

### Horizontal Scaling
- **Stateless Design**: Session data in persistent storage
- **API-Ready**: Modular design for API endpoints
- **Load Balancing**: Support for multiple instances

### Vertical Scaling
- **Memory Optimization**: Efficient data structures
- **CPU Utilization**: Parallel processing capabilities
- **Storage Optimization**: Compressed index storage

### Data Volume Handling
- **Large Documents**: Streaming processing
- **Many Sources**: Configurable result limits
- **Historical Data**: Automatic archiving

## Monitoring and Observability

### Logging
- **Application Logs**: Comprehensive logging at all levels
- **Query Logs**: Database query tracking
- **Error Logs**: Detailed error information
- **Performance Logs**: Timing and resource usage

### Metrics
- **Query Performance**: Response times per source
- **Success Rates**: Query success/failure rates
- **Resource Usage**: Memory and CPU utilization
- **User Activity**: Session and usage statistics

### Health Checks
- **Source Connectivity**: Real-time connection status
- **Index Health**: FAISS index integrity
- **Database Status**: MySQL connection and performance
- **Memory Usage**: System resource monitoring

## Deployment Architecture

### Local Development
```
Developer Machine
├── Python Environment
├── Local MySQL (optional)
├── Document Files
└── Configuration Files
```

### Production Deployment
```
Application Server
├── Python Application
├── FAISS Index Storage
├── SQLite Memory Store
└── Configuration Management

External Services
├── MySQL Database Server
├── JIRA Cloud/Server
└── Document Storage
```

## Configuration Management

### Environment-Based Configuration
- **Development**: Local .env file
- **Production**: Environment variables
- **Testing**: Separate test configuration

### Dynamic Configuration
- **Runtime Settings**: UI-based configuration
- **Source Selection**: User-controlled enabling/disabling
- **Performance Tuning**: Adjustable limits and thresholds

This architecture provides a robust, scalable, and maintainable foundation for the Agentic RAG BDD Test Generator, supporting both current requirements and future enhancements.
