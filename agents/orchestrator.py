"""
Agent Orchestrator
Coordinates execution of all 3 agents
"""
from .query_analyzer import QueryAnalyzerAgent
from .processor import ProcessorAgent
from .formator import FormatorAgent
from core.models import Query
import logging

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Orchestrates the execution of all agents
    Manages workflow between Agent 1 -> Agent 2 -> Agent 3
    """
    
    def __init__(self):
        self.agent1 = QueryAnalyzerAgent(temperature=0.7)
        self.agent2 = ProcessorAgent(temperature=0.7)
        self.agent3 = FormatorAgent(temperature=0.3)
        
        logger.info("AgentOrchestrator initialized with 3 agents")
    
    def process_query(self, input_data):
        """
        Process a user query through Agent 1 and Agent 2
        
        Args:
            input_data (dict): {
                'query': str,
                'query_id': int,
                'document': File (optional)
            }
            
        Returns:
            dict: Combined results from agents
        """
        try:
            logger.info("Starting query processing workflow...")
            
            # Step 1: Agent 1 - Query Analyzer
            logger.info("Executing Agent 1: Query Analyzer")
            agent1_result = self.agent1.execute(input_data)
            
            if agent1_result.get('status') != 'SUCCESS':
                return {
                    'status': 'FAILED',
                    'error': f"Agent 1 failed: {agent1_result.get('error', 'Unknown error')}"
                }
            
            # Prepare input for Agent 2
            agent2_input = {
                'query': input_data.get('query'),
                'query_intent': agent1_result.get('query_intent'),
                'extracted_content': agent1_result.get('extracted_content'),
                'document_type': agent1_result.get('document_type')
            }
            
            # Step 2: Agent 2 - Processor
            logger.info("Executing Agent 2: Processor")
            agent2_result = self.agent2.execute(agent2_input)
            
            if agent2_result.get('status') != 'SUCCESS':
                return {
                    'status': 'FAILED',
                    'error': f"Agent 2 failed: {agent2_result.get('error', 'Unknown error')}"
                }
            
            # Combine results
            final_result = {
                'status': 'SUCCESS',
                'agent1_result': agent1_result,
                'agent2_result': agent2_result,
                'processed_content': agent2_result.get('processed_content'),
                'rag_context': agent2_result.get('rag_context'),
                'recommendations': agent2_result.get('recommendations')
            }
            
            logger.info("Query processing workflow completed successfully")
            return final_result
            
        except Exception as e:
            logger.error(f"Orchestrator error: {str(e)}")
            return {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def generate_document(self, input_data):
        """
        Generate document through all 3 agents
        
        Args:
            input_data (dict): {
                'query': str,
                'query_id': int,
                'document_type': str (NDA, RENTAL, LEGAL_NOTICE, CUSTOM),
                'generate_document': bool
            }
            
        Returns:
            dict: Document generation results
        """
        try:
            logger.info(f"Starting document generation workflow for: {input_data.get('document_type')}")
            
            # Step 1: Agent 1 - Analyze requirements
            logger.info("Executing Agent 1: Analyzing requirements")
            agent1_result = self.agent1.execute({
                'query': input_data.get('query'),
                'document': None
            })
            
            if agent1_result.get('status') != 'SUCCESS':
                return {
                    'status': 'FAILED',
                    'error': f"Agent 1 failed: {agent1_result.get('error', 'Unknown error')}"
                }
            
            # Step 1.5: Check for missing information (if not explicitly skipped)
            if not input_data.get('skip_completeness_check', False):
                requirements_check = self.agent1.analyze_requirements(
                    query=input_data.get('query'),
                    document_type=input_data.get('document_type'),
                    context=input_data.get('context', '')
                )
                
                if not requirements_check.get('is_complete', True):
                    logger.info(f"Document generation paused: Missing {len(requirements_check.get('missing_fields', []))} fields.")
                    return {
                        'status': 'NEEDS_MORE_INFO',
                        'missing_fields': requirements_check.get('missing_fields', []),
                        'agent1_result': agent1_result
                    }

            
            # Step 2: Agent 2 - Process with RAG
            logger.info("Executing Agent 2: Processing with RAG")
            agent2_input = {
                'query': input_data.get('query'),
                'query_intent': agent1_result.get('query_intent'),
                'extracted_content': None,
                'document_type': None
            }
            
            agent2_result = self.agent2.execute(agent2_input)
            
            if agent2_result.get('status') != 'SUCCESS':
                return {
                    'status': 'FAILED',
                    'error': f"Agent 2 failed: {agent2_result.get('error', 'Unknown error')}"
                }
            
            # Step 3: Agent 3 - Format document
            logger.info("Executing Agent 3: Formatting document")
            agent3_input = {
                'document_type': input_data.get('document_type', 'CUSTOM'),
                'processed_content': agent2_result.get('processed_content'),
                'user_data': input_data.get('user_data', {}),
                'query': input_data.get('query')
            }
            
            agent3_result = self.agent3.execute(agent3_input)
            
            if agent3_result.get('status') != 'SUCCESS':
                return {
                    'status': 'FAILED',
                    'error': f"Agent 3 failed: {agent3_result.get('error', 'Unknown error')}"
                }
            
            # Combine results
            final_result = {
                'status': 'SUCCESS',
                'agent1_result': agent1_result,
                'agent2_result': agent2_result,
                'agent3_result': agent3_result,
                'generated_content': agent3_result.get('generated_content'),
                'document_type': input_data.get('document_type')
            }
            
            logger.info("Document generation workflow completed successfully")
            return final_result
            
        except Exception as e:
            logger.error(f"Document generation error: {str(e)}")
            return {
                'status': 'FAILED',
                'error': str(e)
            }
    
    def get_agent_stats(self):
        """Get statistics about agent executions"""
        from core.models import AgentExecution
        
        stats = {
            'total_executions': AgentExecution.objects.count(),
            'successful': AgentExecution.objects.filter(status='SUCCESS').count(),
            'failed': AgentExecution.objects.filter(status='FAILED').count(),
            'by_agent': {
                'analyzer': AgentExecution.objects.filter(agent_name='ANALYZER').count(),
                'processor': AgentExecution.objects.filter(agent_name='PROCESSOR').count(),
                'formator': AgentExecution.objects.filter(agent_name='FORMATOR').count(),
            }
        }
        
        return stats
