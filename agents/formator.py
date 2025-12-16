"""
Agent 3: Formator
Generates formatted legal documents (NDA, Rental Agreement, Legal Notices)
"""
from .base_agent import BaseAgent
from services.rag_service import RAGService
from .prompts import FORMATOR_SYSTEM_PROMPT, DOCUMENT_TEMPLATES, DOCUMENT_GENERATION_PROMPT
import time
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Dynamic LLM Service Import (Groq or Gemini)
if settings.USE_GROQ:
    from services.groq_service import GroqService as LLMService
    logger.info("FormatorAgent will use Groq")
else:
    from services.gemini_service import GeminiService as LLMService
    logger.info("FormatorAgent will use Gemini")


class FormatorAgent(BaseAgent):
    """
    Agent 3: Formats and generates legal documents
    Handles: NDA, Rental Agreement, Legal Notices, Custom documents
    """
    
    def __init__(self, temperature=0.3):
        # Lower temperature for more consistent formatting
        super().__init__("Formator Agent", temperature)
        self.llm = LLMService(temperature=temperature)
        self.rag = RAGService()
        logger.info("FormatorAgent initialized with temperature=0.3 for consistency")
    
    def execute(self, input_data):
        """
        Main execution method
        
        Args:
            input_data (dict): {
                'document_type': str (NDA, RENTAL, LEGAL_NOTICE, CUSTOM),
                'processed_content': str (from Agent 2),
                'user_data': dict (optional - specific data for document),
                'query': str (original query)
            }
            
        Returns:
            dict: Generated document
        """
        start_time = time.time()
        
        try:
            document_type = input_data.get('document_type', 'CUSTOM')
            processed_content = input_data.get('processed_content', '')
            user_data = input_data.get('user_data', {})
            query = input_data.get('query', '')
            
            logger.info(f"FormatorAgent executing for document type: {document_type}")
            
            result = {
                'document_type': document_type,
                'generated_content': None,
                'template_used': None,
                'rag_best_practices': None,
                'formatting_metadata': {},
                'status': 'SUCCESS'
            }
            
            # Step 1: Get template
            template = self._get_template(document_type)
            result['template_used'] = document_type
            
            # Step 2: Query RAG for best practices
            rag_result = self._get_best_practices(document_type)
            result['rag_best_practices'] = rag_result
            
            # Step 3: Generate document
            generated_doc = self._generate_document(
                document_type=document_type,
                template=template,
                requirements=processed_content,
                user_data=user_data,
                rag_context=rag_result
            )
            result['generated_content'] = generated_doc
            
            # Step 4: Add metadata
            result['formatting_metadata'] = {
                'template': document_type,
                'has_rag_context': bool(rag_result),
                'generation_model': self.llm.model_name if hasattr(self.llm, 'model_name') else 'unknown',
                'temperature': self.temperature
            }
            
            execution_time = time.time() - start_time
            result['execution_time'] = execution_time
            
            self.log_execution(input_data, result, execution_time, 'SUCCESS')
            
            logger.info(f"FormatorAgent completed in {execution_time:.2f}s")
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"FormatorAgent error: {error_msg}")
            
            self.log_execution(input_data, {}, execution_time, 'FAILED', error_msg)
            
            return {
                'status': 'FAILED',
                'error': error_msg,
                'execution_time': execution_time
            }
    
    def _get_template(self, document_type):
        """Get document template"""
        return DOCUMENT_TEMPLATES.get(document_type, DOCUMENT_TEMPLATES['CUSTOM'])
    
    def _get_best_practices(self, document_type):
        """Query RAG for document best practices"""
        try:
            query_text = f"Best practices and legal requirements for {document_type} in India"
            
            rag_result = self.rag.query(
                query_text=query_text,
                collection_name="legal_docs",
                k=3
            )
            
            if rag_result['success']:
                return rag_result.get('answer', '')
            else:
                logger.warning(f"RAG best practices query failed: {rag_result.get('error')}")
                return None
                
        except Exception as e:
            logger.error(f"RAG best practices error: {str(e)}")
            return None
    
    def _generate_document(self, document_type, template, requirements, user_data, rag_context):
        """Generate the complete legal document"""
        try:
            prompt = DOCUMENT_GENERATION_PROMPT.format(
                document_type=document_type,
                template=template,
                requirements=requirements,
                user_data=str(user_data) if user_data else "No specific user data provided",
                context=rag_context if rag_context else "No additional context available"
            )
            
            response = self.llm.generate(
                prompt=prompt,
                system_prompt=FORMATOR_SYSTEM_PROMPT
            )
            
            if response['success']:
                return response['response']
            else:
                return f"Document generation failed: {response.get('error', 'Unknown error')}"
                
        except Exception as e:
            logger.error(f"Document generation error: {str(e)}")
            return f"Error generating document: {str(e)}"
