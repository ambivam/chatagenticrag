
"""
JIRA Connector for Agentic RAG BDD Test Generator
Handles JIRA issue retrieval and processing
"""

try:
    from jira import JIRA
    JIRA_AVAILABLE = True
except ImportError:
    JIRA_AVAILABLE = False
    JIRA = None

from typing import List, Dict, Any, Optional
import logging
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)


class JIRAConnector:
    """JIRA connector for retrieving issues and their details"""
    
    def __init__(self, server: str, email: str, api_token: str):
        self.server = server
        self.email = email
        self.api_token = api_token
        self.jira = None
        
        if not JIRA_AVAILABLE:
            logger.warning("JIRA library not available. Please install with: pip install jira")
            return
            
        self._connect()
    
    def _connect(self):
        """Establish JIRA connection"""
        try:
            self.jira = JIRA(
                server=self.server,
                basic_auth=(self.email, self.api_token),
                options={'verify': True}
            )
            logger.info(f"Successfully connected to JIRA server: {self.server}")
        except Exception as e:
            logger.error(f"Error connecting to JIRA: {e}")
            raise
    
    def is_connected(self) -> bool:
        """Check if JIRA connection is active"""
        try:
            if self.jira:
                # Test connection by getting server info
                self.jira.server_info()
                return True
        except Exception:
            return False
        return False
    
    def reconnect(self):
        """Reconnect to JIRA if connection is lost"""
        if not self.is_connected():
            logger.info("Reconnecting to JIRA...")
            self._connect()
    
    def search_issues(self, jql: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """Search JIRA issues using JQL"""
        try:
            self.reconnect()
            issues = self.jira.search_issues(
                jql,
                maxResults=max_results,
                expand='description,comments,attachments'
            )
            
            processed_issues = []
            for issue in issues:
                processed_issue = {
                    'key': issue.key,
                    'summary': issue.fields.summary,
                    'description': getattr(issue.fields, 'description', '') or '',
                    'status': issue.fields.status.name,
                    'priority': getattr(issue.fields.priority, 'name', 'None') if issue.fields.priority else 'None',
                    'issue_type': issue.fields.issuetype.name,
                    'assignee': issue.fields.assignee.displayName if issue.fields.assignee else 'Unassigned',
                    'reporter': issue.fields.reporter.displayName if issue.fields.reporter else 'Unknown',
                    'created': issue.fields.created,
                    'updated': issue.fields.updated,
                    'project': issue.fields.project.key,
                    'labels': getattr(issue.fields, 'labels', []),
                    'components': [comp.name for comp in getattr(issue.fields, 'components', [])],
                    'url': f"{self.server}/browse/{issue.key}"
                }
                
                # Add comments if available
                if hasattr(issue.fields, 'comment') and issue.fields.comment.comments:
                    comments = []
                    for comment in issue.fields.comment.comments[-5:]:  # Last 5 comments
                        comments.append({
                            'author': comment.author.displayName,
                            'body': comment.body,
                            'created': comment.created
                        })
                    processed_issue['recent_comments'] = comments
                
                processed_issues.append(processed_issue)
            
            logger.info(f"Retrieved {len(processed_issues)} JIRA issues")
            return processed_issues
            
        except Exception as e:
            logger.error(f"Error searching JIRA issues: {e}")
            return []
    
    def search_by_text(self, search_terms: List[str], projects: Optional[List[str]] = None,
                      issue_types: Optional[List[str]] = None, max_results: int = 50) -> List[Dict[str, Any]]:
        """Search JIRA issues by text in summary and description"""
        try:
            # Build JQL query
            text_conditions = []
            for term in search_terms:
                # Escape special characters in search terms
                escaped_term = re.escape(term)
                text_conditions.append(f'(summary ~ "{escaped_term}" OR description ~ "{escaped_term}")')
            
            jql_parts = [f"({' OR '.join(text_conditions)})"]
            
            if projects:
                project_list = "', '".join(projects)
                jql_parts.append(f"project in ('{project_list}')")
            
            if issue_types:
                type_list = "', '".join(issue_types)
                jql_parts.append(f"issuetype in ('{type_list}')")
            
            # Add time filter for recent issues (last 2 years)
            two_years_ago = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')
            jql_parts.append(f"created >= '{two_years_ago}'")
            
            jql = " AND ".join(jql_parts) + " ORDER BY updated DESC"
            
            logger.info(f"Executing JQL: {jql}")
            return self.search_issues(jql, max_results)
            
        except Exception as e:
            logger.error(f"Error in text search: {e}")
            return []
    
    def get_projects(self) -> List[Dict[str, str]]:
        """Get list of available projects"""
        try:
            self.reconnect()
            projects = self.jira.projects()
            return [{'key': p.key, 'name': p.name} for p in projects]
        except Exception as e:
            logger.error(f"Error getting projects: {e}")
            return []
    
    def get_issue_types(self) -> List[Dict[str, str]]:
        """Get list of available issue types"""
        try:
            self.reconnect()
            issue_types = self.jira.issue_types()
            return [{'id': it.id, 'name': it.name} for it in issue_types]
        except Exception as e:
            logger.error(f"Error getting issue types: {e}")
            return []
    
    def get_recent_issues(self, days: int = 30, max_results: int = 50) -> List[Dict[str, Any]]:
        """Get recently updated issues"""
        try:
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            jql = f"updated >= '{start_date}' ORDER BY updated DESC"
            return self.search_issues(jql, max_results)
        except Exception as e:
            logger.error(f"Error getting recent issues: {e}")
            return []
    
    def format_for_rag(self, issues: List[Dict[str, Any]]) -> str:
        """Format JIRA issues for RAG processing"""
        formatted_content = []
        
        for issue in issues:
            content = f"""
JIRA Issue: {issue['key']}
Title: {issue['summary']}
Type: {issue['issue_type']}
Status: {issue['status']}
Priority: {issue['priority']}
Project: {issue['project']}
Assignee: {issue['assignee']}

Description:
{issue['description']}

Labels: {', '.join(issue['labels']) if issue['labels'] else 'None'}
Components: {', '.join(issue['components']) if issue['components'] else 'None'}

URL: {issue['url']}
Created: {issue['created']}
Updated: {issue['updated']}
"""
            
            if 'recent_comments' in issue and issue['recent_comments']:
                content += "\nRecent Comments:\n"
                for comment in issue['recent_comments']:
                    content += f"- {comment['author']} ({comment['created']}): {comment['body'][:200]}...\n"
            
            content += "\n" + "="*80 + "\n"
            formatted_content.append(content)
        
        return "\n".join(formatted_content)
