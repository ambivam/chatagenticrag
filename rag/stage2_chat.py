
"""
Stage 2 RAG Processing - Interactive Chat for BDD Test Case Generation
Memory-enabled chat interface that generates Cucumber BDD test cases
"""

import json
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime
import logging

from rag.memory_store import MemoryStore

logger = logging.getLogger(__name__)


class Stage2ChatProcessor:
    """Stage 2 processor for interactive BDD test case generation"""
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.memory_store = MemoryStore()
        self.current_session_id = None
        self.session_context = {}
        self.mysql_connector = None  # Will be set by UI
    
    def start_chat_session(self, stage1_session_id: str) -> str:
        """Start a new chat session based on Stage 1 results"""
        self.current_session_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Load Stage 1 results
        stage1_results = self._load_stage1_results(stage1_session_id)
        
        self.session_context = {
            'chat_session_id': self.current_session_id,
            'stage1_session_id': stage1_session_id,
            'stage1_results': stage1_results,
            'started_at': datetime.now().isoformat(),
            'conversation_history': [],
            'generated_test_cases': []
        }
        
        logger.info(f"Started chat session: {self.current_session_id}")
        return self.current_session_id
    
    def _load_stage1_results(self, session_id: str) -> Dict[str, Any]:
        """Load Stage 1 results from JSON file"""
        session_dir = self.output_dir / session_id
        json_file = session_dir / "raw_results.json"
        
        if json_file.exists():
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading Stage 1 results: {e}")
        
        return {}
    
    def process_chat_message(self, user_message: str) -> Dict[str, Any]:
        """Process user message and generate response"""
        if not self.current_session_id:
            return {
                'success': False,
                'error': 'No active chat session. Please start a session first.',
                'response': ''
            }
        
        try:
            # Add user message to conversation history
            self.session_context['conversation_history'].append({
                'role': 'user',
                'message': user_message,
                'timestamp': datetime.now().isoformat()
            })
            
            # Determine intent and generate response
            intent = self._analyze_intent(user_message)
            response = self._generate_response(user_message, intent)
            
            # Add assistant response to conversation history
            self.session_context['conversation_history'].append({
                'role': 'assistant',
                'message': response,
                'timestamp': datetime.now().isoformat(),
                'intent': intent
            })
            
            # Save session state
            self._save_session_state()
            
            return {
                'success': True,
                'response': response,
                'intent': intent,
                'session_id': self.current_session_id
            }
            
        except Exception as e:
            logger.error(f"Error processing chat message: {e}")
            return {
                'success': False,
                'error': str(e),
                'response': 'Sorry, I encountered an error processing your message.'
            }
    
    def _analyze_intent(self, message: str) -> str:
        """Analyze user message to determine intent"""
        message_lower = message.lower()
        
        # BDD test case generation keywords
        bdd_keywords = ['test case', 'scenario', 'feature', 'given', 'when', 'then', 
                       'cucumber', 'bdd', 'behavior', 'gherkin']
        
        # Information request keywords
        info_keywords = ['what', 'how', 'why', 'explain', 'describe', 'tell me', 'show me']
        
        # Summary keywords
        summary_keywords = ['summary', 'summarize', 'overview', 'recap']
        
        if any(keyword in message_lower for keyword in bdd_keywords):
            return 'generate_test_case'
        elif any(keyword in message_lower for keyword in summary_keywords):
            return 'provide_summary'
        elif any(keyword in message_lower for keyword in info_keywords):
            return 'provide_information'
        else:
            return 'general_conversation'
    
    def _generate_response(self, message: str, intent: str) -> str:
        """Generate response based on intent and context"""
        if intent == 'generate_test_case':
            return self._generate_bdd_test_case(message)
        elif intent == 'provide_summary':
            return self._provide_summary()
        elif intent == 'provide_information':
            return self._provide_information(message)
        else:
            return self._general_conversation_response(message)
    
    def _generate_bdd_test_case(self, message: str) -> str:
        """Generate BDD test case based on user request and available data"""
        try:
            # Extract requirements from message
            requirements = self._extract_requirements(message)
            
            # Get relevant context from Stage 1 results
            relevant_context = self._get_relevant_context(requirements)
            
            # Check for similar existing test cases
            similar_cases = self.memory_store.find_similar_test_cases(
                requirements, threshold=0.7
            )
            
            if similar_cases:
                return self._handle_duplicate_test_case(similar_cases, requirements)
            
            # Generate new test case
            test_case = self._create_bdd_test_case(requirements, relevant_context)
            
            # Store in memory
            self.memory_store.store_test_case(
                test_case=test_case,
                requirements=requirements,
                session_id=self.current_session_id,
                context=relevant_context
            )
            
            # Add to session context
            self.session_context['generated_test_cases'].append({
                'test_case': test_case,
                'requirements': requirements,
                'timestamp': datetime.now().isoformat()
            })
            
            # Log to MySQL if available
            if self.mysql_connector:
                try:
                    self.mysql_connector.log_test_case_generation(
                        session_id=self.current_session_id,
                        test_case=test_case,
                        sources_used=list(relevant_context.keys())
                    )
                except Exception as e:
                    logger.warning(f"Failed to log test case to MySQL: {e}")
            
            return f"Here's a BDD test case based on your requirements:\n\n{test_case}"
            
        except Exception as e:
            logger.error(f"Error generating BDD test case: {e}")
            return "I encountered an error while generating the test case. Please try rephrasing your request."
    
    def _extract_requirements(self, message: str) -> List[str]:
        """Extract requirements and key terms from user message"""
        # Simple keyword extraction - can be enhanced with NLP
        requirements = []
        
        # Look for specific patterns
        patterns = [
            r'test (?:for|that|when) (.+?)(?:\.|$)',
            r'scenario (?:for|where|when) (.+?)(?:\.|$)',
            r'feature (?:for|that) (.+?)(?:\.|$)',
            r'(?:given|when|then) (.+?)(?:\.|$)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            requirements.extend(matches)
        
        # If no patterns found, use the whole message
        if not requirements:
            requirements = [message]
        
        return [req.strip() for req in requirements if req.strip()]
    
    def _get_relevant_context(self, requirements: List[str]) -> Dict[str, List[str]]:
        """Get relevant context from Stage 1 results based on requirements"""
        relevant_context = {}
        
        if not self.session_context.get('stage1_results'):
            return relevant_context
        
        stage1_results = self.session_context['stage1_results'].get('results', {})
        
        for source, source_results in stage1_results.items():
            if not source_results.get('success'):
                continue
            
            relevant_items = []
            results = source_results.get('results', [])
            
            for result in results:
                # Check if any requirement matches the result content
                if self._is_relevant_result(result, requirements):
                    if source == 'faiss':
                        relevant_items.append(result['text'])
                    elif source == 'mysql':
                        relevant_items.append(result['text'])
                    elif source == 'jira':
                        relevant_items.append(f"{result['summary']}: {result['description']}")
            
            if relevant_items:
                relevant_context[source] = relevant_items[:5]  # Limit to top 5 per source
        
        return relevant_context
    
    def _is_relevant_result(self, result: Dict[str, Any], requirements: List[str]) -> bool:
        """Check if a result is relevant to the requirements"""
        # Get text content based on source type
        if 'text' in result:
            content = result['text'].lower()
        elif 'summary' in result:
            content = f"{result['summary']} {result.get('description', '')}".lower()
        else:
            return False
        
        # Check if any requirement terms appear in the content
        for req in requirements:
            req_words = req.lower().split()
            if any(word in content for word in req_words if len(word) > 2):
                return True
        
        return False
    
    def _handle_duplicate_test_case(self, similar_cases: List[Dict[str, Any]], 
                                  requirements: List[str]) -> str:
        """Handle case where similar test cases already exist"""
        response = "I found similar test cases that have already been generated:\n\n"
        
        for i, case in enumerate(similar_cases[:3], 1):  # Show top 3 similar cases
            response += f"**Similar Test Case {i}:**\n"
            response += f"```gherkin\n{case['test_case']}\n```\n"
            response += f"*Generated on: {case['created_at']}*\n\n"
        
        response += "Would you like me to:\n"
        response += "1. Generate a variation of these test cases\n"
        response += "2. Create a completely different test case\n"
        response += "3. Provide more details about the existing test cases\n\n"
        response += "Please let me know how you'd like to proceed!"
        
        return response
    
    def _create_bdd_test_case(self, requirements: List[str], 
                            context: Dict[str, List[str]]) -> str:
        """Create a BDD test case in Cucumber format"""
        # Generate feature name
        feature_name = self._generate_feature_name(requirements)
        
        # Generate scenario
        scenario_name = self._generate_scenario_name(requirements)
        
        # Generate steps based on context and requirements
        steps = self._generate_bdd_steps(requirements, context)
        
        # Format as Cucumber feature
        test_case = f"""Feature: {feature_name}

  Scenario: {scenario_name}
{steps}"""
        
        return test_case
    
    def _generate_feature_name(self, requirements: List[str]) -> str:
        """Generate a feature name from requirements"""
        if not requirements:
            return "User Feature"
        
        # Use the first requirement as base
        base_req = requirements[0]
        
        # Clean and format
        feature_name = base_req.strip().capitalize()
        if not feature_name.endswith('.'):
            feature_name = feature_name.rstrip('.')
        
        # Ensure it's not too long
        if len(feature_name) > 50:
            feature_name = feature_name[:47] + "..."
        
        return feature_name
    
    def _generate_scenario_name(self, requirements: List[str]) -> str:
        """Generate a scenario name from requirements"""
        if not requirements:
            return "User performs action"
        
        # Use the most specific requirement
        scenario_req = max(requirements, key=len)
        
        # Format as scenario
        scenario_name = scenario_req.strip()
        if not scenario_name.startswith(('User', 'System', 'When', 'Given')):
            scenario_name = f"User {scenario_name}"
        
        return scenario_name.capitalize()
    
    def _generate_bdd_steps(self, requirements: List[str], 
                          context: Dict[str, List[str]]) -> str:
        """Generate BDD steps (Given, When, Then)"""
        steps = []
        
        # Generate Given step (preconditions)
        given_step = self._generate_given_step(context)
        steps.append(f"    Given {given_step}")
        
        # Generate When step (action)
        when_step = self._generate_when_step(requirements)
        steps.append(f"    When {when_step}")
        
        # Generate Then step (expected outcome)
        then_step = self._generate_then_step(requirements, context)
        steps.append(f"    Then {then_step}")
        
        # Add additional steps if context suggests them
        additional_steps = self._generate_additional_steps(context)
        steps.extend(additional_steps)
        
        return "\n".join(steps)
    
    def _generate_given_step(self, context: Dict[str, List[str]]) -> str:
        """Generate Given step from context"""
        # Default precondition
        given_options = [
            "the user is on the application",
            "the system is running",
            "the user is logged in",
            "the application is loaded"
        ]
        
        # Try to infer from context
        if 'jira' in context:
            return "there are existing issues in the system"
        elif 'mysql' in context:
            return "the database contains relevant data"
        elif 'faiss' in context:
            return "the system has access to documentation"
        
        return given_options[0]
    
    def _generate_when_step(self, requirements: List[str]) -> str:
        """Generate When step from requirements"""
        if not requirements:
            return "the user performs an action"
        
        # Use the main requirement
        main_req = requirements[0].strip()
        
        # Format as action
        if not main_req.startswith(('the user', 'user', 'I')):
            main_req = f"the user {main_req}"
        
        return main_req.lower()
    
    def _generate_then_step(self, requirements: List[str], 
                          context: Dict[str, List[str]]) -> str:
        """Generate Then step (expected outcome)"""
        # Default outcomes
        then_options = [
            "the action should be completed successfully",
            "the system should respond appropriately",
            "the expected result should be displayed"
        ]
        
        # Try to infer from requirements
        for req in requirements:
            if any(word in req.lower() for word in ['should', 'must', 'will', 'expect']):
                return req.lower().replace('should', 'should').replace('must', 'should')
        
        # Infer from context
        if 'jira' in context:
            return "the relevant issues should be displayed"
        elif 'mysql' in context:
            return "the data should be retrieved correctly"
        elif 'faiss' in context:
            return "the relevant information should be found"
        
        return then_options[0]
    
    def _generate_additional_steps(self, context: Dict[str, List[str]]) -> List[str]:
        """Generate additional And steps if needed"""
        additional_steps = []
        
        # Add validation steps based on context
        if len(context) > 1:
            additional_steps.append("    And the data should be consistent across sources")
        
        if 'jira' in context:
            additional_steps.append("    And the issue details should be accurate")
        
        return additional_steps
    
    def _provide_summary(self) -> str:
        """Provide summary of current session"""
        if not self.session_context:
            return "No active session to summarize."
        
        stage1_results = self.session_context.get('stage1_results', {})
        total_results = stage1_results.get('total_results', 0)
        sources = stage1_results.get('enabled_sources', [])
        generated_cases = len(self.session_context.get('generated_test_cases', []))
        
        summary = f"""## Session Summary

**Stage 1 Query:** {stage1_results.get('query', 'N/A')}
**Sources Used:** {', '.join(sources) if sources else 'None'}
**Total Results Retrieved:** {total_results}
**Test Cases Generated:** {generated_cases}

**Available Data Sources:**
"""
        
        results_by_source = stage1_results.get('results', {})
        for source, source_results in results_by_source.items():
            if source_results.get('success'):
                count = source_results.get('total_count', 0)
                summary += f"- {source.upper()}: {count} results\n"
        
        if generated_cases > 0:
            summary += f"\n**Generated Test Cases:**\n"
            for i, case in enumerate(self.session_context['generated_test_cases'], 1):
                summary += f"{i}. Generated at {case['timestamp']}\n"
        
        return summary
    
    def _provide_information(self, message: str) -> str:
        """Provide information based on available data"""
        # Simple information retrieval from Stage 1 results
        if not self.session_context.get('stage1_results'):
            return "No data available. Please run Stage 1 query first."
        
        # Search through available results
        query_terms = message.lower().split()
        relevant_info = []
        
        results_by_source = self.session_context['stage1_results'].get('results', {})
        
        for source, source_results in results_by_source.items():
            if not source_results.get('success'):
                continue
            
            for result in source_results.get('results', [])[:3]:  # Top 3 per source
                if source == 'faiss' and any(term in result['text'].lower() for term in query_terms):
                    relevant_info.append(f"From {source}: {result['text'][:200]}...")
                elif source == 'jira' and any(term in result['summary'].lower() for term in query_terms):
                    relevant_info.append(f"JIRA Issue {result['key']}: {result['summary']}")
                elif source == 'mysql' and any(term in result['text'].lower() for term in query_terms):
                    relevant_info.append(f"Database: {result['text'][:200]}...")
        
        if relevant_info:
            return "Here's what I found:\n\n" + "\n\n".join(relevant_info[:5])
        else:
            return "I couldn't find specific information about that. Could you be more specific or try a different question?"
    
    def _general_conversation_response(self, message: str) -> str:
        """Handle general conversation"""
        responses = [
            "I'm here to help you generate BDD test cases based on the data we retrieved. What would you like to test?",
            "I can help you create Cucumber test scenarios. What functionality would you like to test?",
            "Let me know what kind of test case you'd like to generate, and I'll create it based on the available data.",
            "I'm ready to help with BDD test case generation. What requirements do you have in mind?"
        ]
        
        # Simple response selection based on message content
        if 'help' in message.lower():
            return responses[0]
        elif 'test' in message.lower():
            return responses[1]
        else:
            return responses[2]
    
    def _save_session_state(self):
        """Save current session state to file"""
        if not self.current_session_id:
            return
        
        session_dir = self.output_dir / self.current_session_id
        session_dir.mkdir(exist_ok=True)
        
        # Save session state
        state_file = session_dir / "chat_session.json"
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(self.session_context, f, indent=2, ensure_ascii=False, default=str)
        
        # Save conversation as markdown
        conversation_file = session_dir / "conversation.md"
        self._save_conversation_markdown(conversation_file)
        
        # Save generated test cases
        if self.session_context.get('generated_test_cases'):
            test_cases_file = session_dir / "generated_test_cases.feature"
            self._save_test_cases_file(test_cases_file)
    
    def _save_conversation_markdown(self, file_path: Path):
        """Save conversation history as markdown"""
        content = f"# Chat Session: {self.current_session_id}\n\n"
        content += f"**Started:** {self.session_context['started_at']}\n"
        content += f"**Based on Stage 1 Session:** {self.session_context['stage1_session_id']}\n\n"
        
        for entry in self.session_context['conversation_history']:
            role = "**User**" if entry['role'] == 'user' else "**Assistant**"
            content += f"{role}: {entry['message']}\n\n"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _save_test_cases_file(self, file_path: Path):
        """Save all generated test cases as a Cucumber feature file"""
        content = "# Generated BDD Test Cases\n\n"
        
        for i, case_data in enumerate(self.session_context['generated_test_cases'], 1):
            content += f"# Test Case {i} - Generated at {case_data['timestamp']}\n"
            content += case_data['test_case'] + "\n\n"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def get_session_files(self) -> List[str]:
        """Get list of files generated for current session"""
        if not self.current_session_id:
            return []
        
        session_dir = self.output_dir / self.current_session_id
        if not session_dir.exists():
            return []
        
        return [str(f) for f in session_dir.glob("*") if f.is_file()]
