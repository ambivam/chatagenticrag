
"""
Memory Store for BDD Test Case Generation
Stores and retrieves generated test cases to avoid duplicates
"""

import sqlite3
import json
import hashlib
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MemoryStore:
    """Memory store for tracking generated test cases and avoiding duplicates"""
    
    def __init__(self, db_path: str = "memory_store.db"):
        self.db_path = Path(db_path)
        self.connection = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize SQLite database for memory storage"""
        try:
            self.connection = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self.connection.row_factory = sqlite3.Row  # Enable dict-like access
            
            # Create tables
            self._create_tables()
            logger.info(f"Memory store initialized: {self.db_path}")
            
        except Exception as e:
            logger.error(f"Error initializing memory store: {e}")
            raise
    
    def _create_tables(self):
        """Create necessary tables for memory storage"""
        cursor = self.connection.cursor()
        
        # Test cases table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS test_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_case_hash TEXT UNIQUE NOT NULL,
                test_case_content TEXT NOT NULL,
                requirements TEXT NOT NULL,
                session_id TEXT NOT NULL,
                context_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Requirements index table for similarity search
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS requirements_index (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_case_id INTEGER NOT NULL,
                requirement_text TEXT NOT NULL,
                requirement_hash TEXT NOT NULL,
                FOREIGN KEY (test_case_id) REFERENCES test_cases (id)
            )
        """)
        
        # Session tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                session_type TEXT NOT NULL,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_test_case_hash ON test_cases(test_case_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_requirement_hash ON requirements_index(requirement_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_id ON test_cases(session_id)")
        
        self.connection.commit()
    
    def _generate_hash(self, content: str) -> str:
        """Generate hash for content deduplication"""
        return hashlib.md5(content.lower().strip().encode()).hexdigest()
    
    def store_test_case(self, test_case: str, requirements: List[str], 
                       session_id: str, context: Dict[str, Any] = None) -> bool:
        """Store a generated test case with its requirements and context"""
        try:
            cursor = self.connection.cursor()
            
            # Generate hash for the test case
            test_case_hash = self._generate_hash(test_case)
            
            # Check if test case already exists
            cursor.execute("SELECT id FROM test_cases WHERE test_case_hash = ?", (test_case_hash,))
            existing = cursor.fetchone()
            
            if existing:
                logger.info(f"Test case already exists with hash: {test_case_hash}")
                return False
            
            # Insert test case
            cursor.execute("""
                INSERT INTO test_cases (test_case_hash, test_case_content, requirements, 
                                      session_id, context_data)
                VALUES (?, ?, ?, ?, ?)
            """, (
                test_case_hash,
                test_case,
                json.dumps(requirements),
                session_id,
                json.dumps(context) if context else None
            ))
            
            test_case_id = cursor.lastrowid
            
            # Store individual requirements for similarity search
            for requirement in requirements:
                req_hash = self._generate_hash(requirement)
                cursor.execute("""
                    INSERT INTO requirements_index (test_case_id, requirement_text, requirement_hash)
                    VALUES (?, ?, ?)
                """, (test_case_id, requirement, req_hash))
            
            self.connection.commit()
            logger.info(f"Stored test case with ID: {test_case_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing test case: {e}")
            self.connection.rollback()
            return False
    
    def find_similar_test_cases(self, requirements: List[str], 
                               threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Find similar test cases based on requirements"""
        try:
            cursor = self.connection.cursor()
            similar_cases = []
            
            # Generate hashes for input requirements
            req_hashes = [self._generate_hash(req) for req in requirements]
            
            if not req_hashes:
                return similar_cases
            
            # Find test cases with matching requirement hashes
            placeholders = ','.join(['?' for _ in req_hashes])
            query = f"""
                SELECT tc.*, COUNT(ri.requirement_hash) as match_count,
                       (COUNT(ri.requirement_hash) * 1.0 / ?) as similarity_score
                FROM test_cases tc
                JOIN requirements_index ri ON tc.id = ri.test_case_id
                WHERE ri.requirement_hash IN ({placeholders})
                GROUP BY tc.id
                HAVING similarity_score >= ?
                ORDER BY similarity_score DESC, tc.created_at DESC
                LIMIT 10
            """
            
            params = [len(requirements)] + req_hashes + [threshold]
            cursor.execute(query, params)
            
            for row in cursor.fetchall():
                similar_case = {
                    'id': row['id'],
                    'test_case': row['test_case_content'],
                    'requirements': json.loads(row['requirements']),
                    'session_id': row['session_id'],
                    'created_at': row['created_at'],
                    'similarity_score': row['similarity_score'],
                    'context': json.loads(row['context_data']) if row['context_data'] else None
                }
                similar_cases.append(similar_case)
            
            logger.info(f"Found {len(similar_cases)} similar test cases")
            return similar_cases
            
        except Exception as e:
            logger.error(f"Error finding similar test cases: {e}")
            return []
    
    def get_test_case_by_id(self, test_case_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific test case by ID"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM test_cases WHERE id = ?", (test_case_id,))
            row = cursor.fetchone()
            
            if row:
                return {
                    'id': row['id'],
                    'test_case': row['test_case_content'],
                    'requirements': json.loads(row['requirements']),
                    'session_id': row['session_id'],
                    'created_at': row['created_at'],
                    'context': json.loads(row['context_data']) if row['context_data'] else None
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting test case by ID: {e}")
            return None
    
    def get_session_test_cases(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all test cases for a specific session"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT * FROM test_cases 
                WHERE session_id = ? 
                ORDER BY created_at DESC
            """, (session_id,))
            
            test_cases = []
            for row in cursor.fetchall():
                test_case = {
                    'id': row['id'],
                    'test_case': row['test_case_content'],
                    'requirements': json.loads(row['requirements']),
                    'session_id': row['session_id'],
                    'created_at': row['created_at'],
                    'context': json.loads(row['context_data']) if row['context_data'] else None
                }
                test_cases.append(test_case)
            
            return test_cases
            
        except Exception as e:
            logger.error(f"Error getting session test cases: {e}")
            return []
    
    def search_test_cases(self, search_term: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search test cases by content or requirements"""
        try:
            cursor = self.connection.cursor()
            search_pattern = f"%{search_term}%"
            
            cursor.execute("""
                SELECT * FROM test_cases 
                WHERE test_case_content LIKE ? OR requirements LIKE ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (search_pattern, search_pattern, limit))
            
            test_cases = []
            for row in cursor.fetchall():
                test_case = {
                    'id': row['id'],
                    'test_case': row['test_case_content'],
                    'requirements': json.loads(row['requirements']),
                    'session_id': row['session_id'],
                    'created_at': row['created_at'],
                    'context': json.loads(row['context_data']) if row['context_data'] else None
                }
                test_cases.append(test_case)
            
            return test_cases
            
        except Exception as e:
            logger.error(f"Error searching test cases: {e}")
            return []
    
    def update_session_activity(self, session_id: str, session_type: str = "chat", 
                               metadata: Dict[str, Any] = None):
        """Update session activity tracking"""
        try:
            cursor = self.connection.cursor()
            
            # Insert or update session record
            cursor.execute("""
                INSERT OR REPLACE INTO sessions (session_id, session_type, last_activity, metadata)
                VALUES (?, ?, CURRENT_TIMESTAMP, ?)
            """, (session_id, session_type, json.dumps(metadata) if metadata else None))
            
            self.connection.commit()
            
        except Exception as e:
            logger.error(f"Error updating session activity: {e}")
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent sessions"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT * FROM sessions 
                ORDER BY last_activity DESC 
                LIMIT ?
            """, (limit,))
            
            sessions = []
            for row in cursor.fetchall():
                session = {
                    'session_id': row['session_id'],
                    'session_type': row['session_type'],
                    'started_at': row['started_at'],
                    'last_activity': row['last_activity'],
                    'metadata': json.loads(row['metadata']) if row['metadata'] else None
                }
                sessions.append(session)
            
            return sessions
            
        except Exception as e:
            logger.error(f"Error getting recent sessions: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get memory store statistics"""
        try:
            cursor = self.connection.cursor()
            
            # Total test cases
            cursor.execute("SELECT COUNT(*) as total FROM test_cases")
            total_test_cases = cursor.fetchone()['total']
            
            # Test cases by session
            cursor.execute("""
                SELECT session_id, COUNT(*) as count 
                FROM test_cases 
                GROUP BY session_id 
                ORDER BY count DESC 
                LIMIT 10
            """)
            top_sessions = cursor.fetchall()
            
            # Recent activity
            cursor.execute("""
                SELECT DATE(created_at) as date, COUNT(*) as count 
                FROM test_cases 
                WHERE created_at >= date('now', '-30 days')
                GROUP BY DATE(created_at) 
                ORDER BY date DESC
            """)
            recent_activity = cursor.fetchall()
            
            return {
                'total_test_cases': total_test_cases,
                'top_sessions': [dict(row) for row in top_sessions],
                'recent_activity': [dict(row) for row in recent_activity]
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {'total_test_cases': 0, 'top_sessions': [], 'recent_activity': []}
    
    def delete_test_case(self, test_case_id: int) -> bool:
        """Delete a test case and its requirements"""
        try:
            cursor = self.connection.cursor()
            
            # Delete from requirements index first
            cursor.execute("DELETE FROM requirements_index WHERE test_case_id = ?", (test_case_id,))
            
            # Delete test case
            cursor.execute("DELETE FROM test_cases WHERE id = ?", (test_case_id,))
            
            self.connection.commit()
            
            if cursor.rowcount > 0:
                logger.info(f"Deleted test case with ID: {test_case_id}")
                return True
            else:
                logger.warning(f"No test case found with ID: {test_case_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting test case: {e}")
            self.connection.rollback()
            return False
    
    def cleanup_old_sessions(self, days_old: int = 30) -> int:
        """Clean up old sessions and their test cases"""
        try:
            cursor = self.connection.cursor()
            
            # Get old session IDs
            cursor.execute("""
                SELECT session_id FROM sessions 
                WHERE last_activity < date('now', '-{} days')
            """.format(days_old))
            
            old_sessions = [row['session_id'] for row in cursor.fetchall()]
            
            if not old_sessions:
                return 0
            
            # Delete test cases for old sessions
            placeholders = ','.join(['?' for _ in old_sessions])
            cursor.execute(f"""
                DELETE FROM requirements_index 
                WHERE test_case_id IN (
                    SELECT id FROM test_cases WHERE session_id IN ({placeholders})
                )
            """, old_sessions)
            
            cursor.execute(f"DELETE FROM test_cases WHERE session_id IN ({placeholders})", old_sessions)
            cursor.execute(f"DELETE FROM sessions WHERE session_id IN ({placeholders})", old_sessions)
            
            self.connection.commit()
            
            deleted_count = len(old_sessions)
            logger.info(f"Cleaned up {deleted_count} old sessions")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old sessions: {e}")
            self.connection.rollback()
            return 0
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Memory store connection closed")
