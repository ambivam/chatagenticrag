
"""
MySQL Database Connector for Agentic RAG BDD Test Generator
Handles structured business data retrieval and logging
"""

try:
    import mysql.connector
    from mysql.connector import Error
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    mysql = None
    Error = Exception

import pandas as pd
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class MySQLConnector:
    """MySQL database connector with connection pooling and error handling"""
    
    def __init__(self, host: str, port: int, user: str, password: str, database: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.connection = None
        
        if not MYSQL_AVAILABLE:
            logger.warning("MySQL connector not available. Please install with: pip install mysql-connector-python")
            return
            
        self._connect()
    
    def _connect(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                autocommit=True,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            logger.info(f"Successfully connected to MySQL database: {self.database}")
        except Error as e:
            logger.error(f"Error connecting to MySQL: {e}")
            raise
    
    def is_connected(self) -> bool:
        """Check if database connection is active"""
        return self.connection and self.connection.is_connected()
    
    def reconnect(self):
        """Reconnect to database if connection is lost"""
        if not self.is_connected():
            logger.info("Reconnecting to MySQL database...")
            self._connect()
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        """Execute SELECT query and return results as list of dictionaries"""
        try:
            self.reconnect()
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            results = cursor.fetchall()
            cursor.close()
            logger.info(f"Query executed successfully, returned {len(results)} rows")
            return results
        except Error as e:
            logger.error(f"Error executing query: {e}")
            return []
    
    def execute_update(self, query: str, params: Optional[tuple] = None) -> int:
        """Execute INSERT/UPDATE/DELETE query and return affected rows"""
        try:
            self.reconnect()
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            affected_rows = cursor.rowcount
            cursor.close()
            logger.info(f"Update query executed, affected {affected_rows} rows")
            return affected_rows
        except Error as e:
            logger.error(f"Error executing update query: {e}")
            return 0
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get table schema information"""
        query = """
        SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_COMMENT
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
        """
        return self.execute_query(query, (self.database, table_name))
    
    def get_all_tables(self) -> List[str]:
        """Get list of all tables in the database"""
        query = "SHOW TABLES"
        results = self.execute_query(query)
        return [list(row.values())[0] for row in results]
    
    def search_business_data(self, search_terms: List[str], tables: Optional[List[str]] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Search for business data across specified tables"""
        if not tables:
            tables = self.get_all_tables()
        
        all_results = []
        
        for table in tables:
            try:
                # Get table schema to identify text columns
                schema = self.get_table_schema(table)
                text_columns = [col['COLUMN_NAME'] for col in schema 
                              if col['DATA_TYPE'] in ('varchar', 'text', 'longtext', 'mediumtext')]
                
                if not text_columns:
                    continue
                
                # Build search query
                where_conditions = []
                params = []
                
                for term in search_terms:
                    term_conditions = []
                    for col in text_columns:
                        term_conditions.append(f"{col} LIKE %s")
                        params.append(f"%{term}%")
                    where_conditions.append(f"({' OR '.join(term_conditions)})")
                
                query = f"""
                SELECT *, '{table}' as source_table
                FROM {table}
                WHERE {' AND '.join(where_conditions)}
                LIMIT {limit}
                """
                
                results = self.execute_query(query, tuple(params))
                all_results.extend(results)
                
            except Exception as e:
                logger.warning(f"Error searching table {table}: {e}")
                continue
        
        return all_results[:limit]
    
    def log_query_session(self, session_id: str, query: str, sources_used: List[str], 
                         results_count: int, stage: str) -> bool:
        """Log query session for tracking and analytics"""
        try:
            query_log = """
            INSERT INTO query_logs (session_id, query_text, sources_used, results_count, 
                                  stage, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            params = (
                session_id,
                query,
                json.dumps(sources_used),
                results_count,
                stage,
                datetime.now()
            )
            return self.execute_update(query_log, params) > 0
        except Exception as e:
            logger.error(f"Error logging query session: {e}")
            return False
    
    def log_test_case_generation(self, session_id: str, test_case: str, 
                               sources_used: List[str]) -> bool:
        """Log generated test case"""
        try:
            log_query = """
            INSERT INTO test_case_logs (session_id, test_case_content, sources_used, created_at)
            VALUES (%s, %s, %s, %s)
            """
            params = (
                session_id,
                test_case,
                json.dumps(sources_used),
                datetime.now()
            )
            return self.execute_update(log_query, params) > 0
        except Exception as e:
            logger.error(f"Error logging test case: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("MySQL connection closed")
