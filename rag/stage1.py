
"""
Stage 1 RAG Processing - Query Sources and Store Results
Retrieves information from selected sources and stores in markdown/text files
"""

import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import logging

from connectors.faiss_manager import FAISSManager
from connectors.mysql_connector import MySQLConnector
from connectors.jira_connector import JIRAConnector

logger = logging.getLogger(__name__)


class Stage1Processor:
    """Stage 1 RAG processor for querying sources and storing results"""
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize connectors (will be set by UI)
        self.faiss_manager = None
        self.mysql_connector = None
        self.jira_connector = None
        
        # Session tracking
        self.current_session_id = None
        self.session_results = {}
    
    def initialize_connectors(self, config: Dict[str, Any]):
        """Initialize connectors based on configuration"""
        try:
            # Initialize FAISS if enabled
            if config.get('enable_faiss', False):
                faiss_config = config.get('faiss', {})
                self.faiss_manager = FAISSManager(
                    index_path=faiss_config.get('index_path', 'faiss_index'),
                    model_name=faiss_config.get('model_name', 'all-MiniLM-L6-v2')
                )
                logger.info("FAISS manager initialized")
            
            # Initialize MySQL if enabled
            if config.get('enable_mysql', False):
                mysql_config = config.get('mysql', {})
                self.mysql_connector = MySQLConnector(
                    host=mysql_config['host'],
                    port=mysql_config['port'],
                    user=mysql_config['user'],
                    password=mysql_config['password'],
                    database=mysql_config['database']
                )
                logger.info("MySQL connector initialized")
            
            # Initialize JIRA if enabled
            if config.get('enable_jira', False):
                jira_config = config.get('jira', {})
                self.jira_connector = JIRAConnector(
                    server=jira_config['server'],
                    email=jira_config['email'],
                    api_token=jira_config['api_token']
                )
                logger.info("JIRA connector initialized")
                
        except Exception as e:
            logger.error(f"Error initializing connectors: {e}")
            raise
    
    def start_session(self, query: str, enabled_sources: List[str]) -> str:
        """Start a new query session"""
        self.current_session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.session_results = {
            'session_id': self.current_session_id,
            'query': query,
            'enabled_sources': enabled_sources,
            'started_at': datetime.now().isoformat(),
            'results': {}
        }
        
        logger.info(f"Started new session: {self.current_session_id}")
        return self.current_session_id
    
    def query_faiss(self, query: str, max_results: int = 20) -> Dict[str, Any]:
        """Query FAISS vector store"""
        if not self.faiss_manager:
            return {'success': False, 'error': 'FAISS not initialized', 'results': []}
        
        try:
            logger.info("Querying FAISS vector store...")
            results = self.faiss_manager.search(query, k=max_results, score_threshold=0.3)
            
            # Format results for storage
            formatted_results = []
            for result in results:
                formatted_results.append({
                    'text': result['text'],
                    'score': result['score'],
                    'source': result['metadata'].get('source', 'unknown'),
                    'type': result['metadata'].get('type', 'unknown'),
                    'metadata': result['metadata']
                })
            
            logger.info(f"FAISS returned {len(formatted_results)} results")
            return {
                'success': True,
                'source': 'faiss',
                'results': formatted_results,
                'total_count': len(formatted_results)
            }
            
        except Exception as e:
            logger.error(f"Error querying FAISS: {e}")
            return {'success': False, 'error': str(e), 'results': []}
    
    def query_mysql(self, query: str, max_results: int = 20) -> Dict[str, Any]:
        """Query MySQL database"""
        if not self.mysql_connector:
            return {'success': False, 'error': 'MySQL not initialized', 'results': []}
        
        try:
            logger.info("Querying MySQL database...")
            
            # Extract search terms from query
            search_terms = self._extract_search_terms(query)
            
            # Search business data
            results = self.mysql_connector.search_business_data(
                search_terms=search_terms,
                limit=max_results
            )
            
            # Format results
            formatted_results = []
            for result in results:
                # Convert result to readable format
                table_name = result.pop('source_table', 'unknown')
                formatted_result = {
                    'table': table_name,
                    'data': result,
                    'text': self._format_mysql_result(result, table_name)
                }
                formatted_results.append(formatted_result)
            
            logger.info(f"MySQL returned {len(formatted_results)} results")
            return {
                'success': True,
                'source': 'mysql',
                'results': formatted_results,
                'total_count': len(formatted_results)
            }
            
        except Exception as e:
            logger.error(f"Error querying MySQL: {e}")
            return {'success': False, 'error': str(e), 'results': []}
    
    def query_jira(self, query: str, max_results: int = 20) -> Dict[str, Any]:
        """Query JIRA issues"""
        if not self.jira_connector:
            return {'success': False, 'error': 'JIRA not initialized', 'results': []}
        
        try:
            logger.info("Querying JIRA issues...")
            
            # Extract search terms from query
            search_terms = self._extract_search_terms(query)
            
            # Search JIRA issues
            results = self.jira_connector.search_by_text(
                search_terms=search_terms,
                max_results=max_results
            )
            
            logger.info(f"JIRA returned {len(results)} results")
            return {
                'success': True,
                'source': 'jira',
                'results': results,
                'total_count': len(results)
            }
            
        except Exception as e:
            logger.error(f"Error querying JIRA: {e}")
            return {'success': False, 'error': str(e), 'results': []}
    
    def _extract_search_terms(self, query: str) -> List[str]:
        """Extract meaningful search terms from query"""
        # Simple keyword extraction - can be enhanced with NLP
        import re
        
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
            'before', 'after', 'above', 'below', 'between', 'among', 'is', 'are',
            'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does',
            'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can'
        }
        
        # Extract words (alphanumeric sequences)
        words = re.findall(r'\b\w+\b', query.lower())
        
        # Filter out stop words and short words
        meaningful_words = [word for word in words 
                          if word not in stop_words and len(word) > 2]
        
        return meaningful_words[:10]  # Limit to top 10 terms
    
    def _format_mysql_result(self, result: Dict[str, Any], table_name: str) -> str:
        """Format MySQL result for text storage"""
        formatted = f"Table: {table_name}\n"
        for key, value in result.items():
            formatted += f"{key}: {value}\n"
        return formatted
    
    def process_query(self, query: str, enabled_sources: List[str], 
                     max_results_per_source: int = 20) -> Dict[str, Any]:
        """Process query across all enabled sources"""
        session_id = self.start_session(query, enabled_sources)
        
        all_results = {}
        total_results = 0
        
        # Query each enabled source
        if 'faiss' in enabled_sources:
            faiss_results = self.query_faiss(query, max_results_per_source)
            all_results['faiss'] = faiss_results
            if faiss_results['success']:
                total_results += faiss_results['total_count']
        
        if 'mysql' in enabled_sources:
            mysql_results = self.query_mysql(query, max_results_per_source)
            all_results['mysql'] = mysql_results
            if mysql_results['success']:
                total_results += mysql_results['total_count']
        
        if 'jira' in enabled_sources:
            jira_results = self.query_jira(query, max_results_per_source)
            all_results['jira'] = jira_results
            if jira_results['success']:
                total_results += jira_results['total_count']
        
        # Store results
        self.session_results['results'] = all_results
        self.session_results['total_results'] = total_results
        self.session_results['completed_at'] = datetime.now().isoformat()
        
        # Save to files
        self._save_results_to_files()
        
        # Log to MySQL if available
        if self.mysql_connector:
            try:
                self.mysql_connector.log_query_session(
                    session_id=session_id,
                    query=query,
                    sources_used=enabled_sources,
                    results_count=total_results,
                    stage='stage1'
                )
            except Exception as e:
                logger.warning(f"Failed to log session to MySQL: {e}")
        
        return {
            'session_id': session_id,
            'total_results': total_results,
            'results_by_source': all_results,
            'output_files': self._get_output_files()
        }
    
    def _save_results_to_files(self):
        """Save query results to markdown and text files"""
        if not self.session_results:
            return
        
        session_id = self.session_results['session_id']
        query = self.session_results['query']
        
        # Create session directory
        session_dir = self.output_dir / session_id
        session_dir.mkdir(exist_ok=True)
        
        # Save summary file
        summary_file = session_dir / "summary.md"
        self._write_summary_file(summary_file)
        
        # Save detailed results for each source
        for source, results in self.session_results['results'].items():
            if results['success'] and results['results']:
                source_file = session_dir / f"{source}_results.md"
                self._write_source_results(source_file, source, results)
        
        # Save raw JSON for programmatic access
        json_file = session_dir / "raw_results.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.session_results, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Results saved to {session_dir}")
    
    def _write_summary_file(self, file_path: Path):
        """Write summary markdown file"""
        content = f"""# Query Results Summary

**Session ID:** {self.session_results['session_id']}
**Query:** {self.session_results['query']}
**Started:** {self.session_results['started_at']}
**Completed:** {self.session_results.get('completed_at', 'In progress')}
**Total Results:** {self.session_results.get('total_results', 0)}

## Sources Queried

"""
        
        for source in self.session_results['enabled_sources']:
            source_results = self.session_results['results'].get(source, {})
            if source_results.get('success'):
                count = source_results.get('total_count', 0)
                content += f"- **{source.upper()}**: {count} results\n"
            else:
                error = source_results.get('error', 'Unknown error')
                content += f"- **{source.upper()}**: Failed ({error})\n"
        
        content += f"""
## Files Generated

- `summary.md` - This summary file
- `raw_results.json` - Complete raw results in JSON format
"""
        
        for source in self.session_results['enabled_sources']:
            if self.session_results['results'].get(source, {}).get('success'):
                content += f"- `{source}_results.md` - Detailed {source.upper()} results\n"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _write_source_results(self, file_path: Path, source: str, results: Dict[str, Any]):
        """Write detailed source results to markdown file"""
        content = f"# {source.upper()} Query Results\n\n"
        content += f"**Total Results:** {results['total_count']}\n\n"
        
        if source == 'faiss':
            content += self._format_faiss_results(results['results'])
        elif source == 'mysql':
            content += self._format_mysql_results(results['results'])
        elif source == 'jira':
            content += self._format_jira_results(results['results'])
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _format_faiss_results(self, results: List[Dict[str, Any]]) -> str:
        """Format FAISS results for markdown"""
        content = ""
        for i, result in enumerate(results, 1):
            content += f"## Result {i}\n\n"
            content += f"**Source:** {result['source']}\n"
            content += f"**Type:** {result['type']}\n"
            content += f"**Similarity Score:** {result['score']:.3f}\n\n"
            content += f"**Content:**\n```\n{result['text']}\n```\n\n"
            content += "---\n\n"
        return content
    
    def _format_mysql_results(self, results: List[Dict[str, Any]]) -> str:
        """Format MySQL results for markdown"""
        content = ""
        for i, result in enumerate(results, 1):
            content += f"## Result {i}\n\n"
            content += f"**Table:** {result['table']}\n\n"
            content += f"**Data:**\n```\n{result['text']}\n```\n\n"
            content += "---\n\n"
        return content
    
    def _format_jira_results(self, results: List[Dict[str, Any]]) -> str:
        """Format JIRA results for markdown"""
        content = ""
        for i, issue in enumerate(results, 1):
            content += f"## Issue {i}: {issue['key']}\n\n"
            content += f"**Title:** {issue['summary']}\n"
            content += f"**Type:** {issue['issue_type']}\n"
            content += f"**Status:** {issue['status']}\n"
            content += f"**Priority:** {issue['priority']}\n"
            content += f"**Project:** {issue['project']}\n"
            content += f"**Assignee:** {issue['assignee']}\n"
            content += f"**URL:** {issue['url']}\n\n"
            
            if issue['description']:
                content += f"**Description:**\n{issue['description']}\n\n"
            
            if issue.get('labels'):
                content += f"**Labels:** {', '.join(issue['labels'])}\n\n"
            
            if issue.get('recent_comments'):
                content += "**Recent Comments:**\n"
                for comment in issue['recent_comments']:
                    content += f"- {comment['author']}: {comment['body'][:200]}...\n"
                content += "\n"
            
            content += "---\n\n"
        return content
    
    def _get_output_files(self) -> List[str]:
        """Get list of generated output files"""
        if not self.current_session_id:
            return []
        
        session_dir = self.output_dir / self.current_session_id
        if not session_dir.exists():
            return []
        
        return [str(f) for f in session_dir.glob("*") if f.is_file()]
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get summary of a previous session"""
        session_dir = self.output_dir / session_id
        json_file = session_dir / "raw_results.json"
        
        if json_file.exists():
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading session {session_id}: {e}")
        
        return None
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all available sessions"""
        sessions = []
        
        for session_dir in self.output_dir.glob("session_*"):
            if session_dir.is_dir():
                json_file = session_dir / "raw_results.json"
                if json_file.exists():
                    try:
                        with open(json_file, 'r', encoding='utf-8') as f:
                            session_data = json.load(f)
                            sessions.append({
                                'session_id': session_data['session_id'],
                                'query': session_data['query'],
                                'started_at': session_data['started_at'],
                                'total_results': session_data.get('total_results', 0),
                                'sources': session_data['enabled_sources']
                            })
                    except Exception as e:
                        logger.warning(f"Error reading session {session_dir.name}: {e}")
        
        # Sort by start time (newest first)
        sessions.sort(key=lambda x: x['started_at'], reverse=True)
        return sessions
