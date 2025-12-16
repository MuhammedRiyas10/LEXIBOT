"""
Agent 2: Processor
Processes analyzed queries with OCR, Brief Analysis, LLM reasoning, and RAG
"""
from .base_agent import BaseAgent
from services.rag_service import RAGService
from .prompts import PROCESSOR_SYSTEM_PROMPT, DOCUMENT_ANALYSIS_PROMPT
import time
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Dynamic LLM Service Import (Groq or Gemini)
if settings.USE_GROQ:
    from services.groq_service import GroqService as LLMService
    logger.info("ProcessorAgent will use Groq")
else:
    from services.gemini_service import GeminiService as LLMService
    logger.info("ProcessorAgent will use Gemini")


class ProcessorAgent(BaseAgent):
    """
    Agent 2: Processes queries with deep analysis
    Handles: Brief Analysis, LLM reasoning, RAG retrieval
    """
    
    def __init__(self, temperature=0.7):
        super().__init__("Processor Agent", temperature)
        self.llm = LLMService(temperature=temperature)
        self.rag = RAGService()
        logger.info("ProcessorAgent initialized")
    
    def execute(self, input_data):
        """
        Main execution method
        
        Args:
            input_data (dict): {
                'query': str,
                'query_intent': dict (from Agent 1),
                'extracted_content': str (from Agent 1),
                'document_type': str (from Agent 1)
            }
            
        Returns:
            dict: Processing results
        """
        start_time = time.time()
        
        try:
            query = input_data.get('query', '')
            query_intent = input_data.get('query_intent', {})
            extracted_content = input_data.get('extracted_content', '')
            document_type = input_data.get('document_type', None)
            
            logger.info(f"ProcessorAgent executing for query: {query[:50]}...")
            
            result = {
                'brief_analysis': None,
                'rag_context': None,
                'llm_response': None,
                'processed_content': None,
                'recommendations': None,
                'status': 'SUCCESS'
            }
            
            # Step 1: Brief Analysis (if document provided)
            if extracted_content:
                brief_analysis = self._analyze_document(
                    content=extracted_content,
                    document_type=document_type
                )
                result['brief_analysis'] = brief_analysis
            
            # Step 2: RAG Query (retrieve relevant legal knowledge)
            rag_result = self._query_rag(query)
            if rag_result['success']:
                result['rag_context'] = {
                    'answer': rag_result.get('answer', ''),
                    'sources': rag_result.get('source_documents', [])
                }
            else:
                # RAG failed (maybe no documents indexed yet)
                result['rag_context'] = {
                    'answer': 'No RAG context available. Vector store may be empty.',
                    'sources': []
                }
                logger.warning("RAG query failed - continuing without context")
            
            # Step 3: LLM Processing with all context
            llm_response = self._process_with_llm(
                query=query,
                query_intent=query_intent,
                brief_analysis=result.get('brief_analysis', ''),
                rag_context=result['rag_context']['answer']
            )
            result['llm_response'] = llm_response
            result['processed_content'] = llm_response
            
            # Step 4: Generate recommendations
            recommendations = self._generate_recommendations(
                query_intent=query_intent,
                llm_response=llm_response
            )
            result['recommendations'] = recommendations
            
            execution_time = time.time() - start_time
            result['execution_time'] = execution_time
            
            self.log_execution(input_data, result, execution_time, 'SUCCESS')
            
            logger.info(f"ProcessorAgent completed in {execution_time:.2f}s")
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"ProcessorAgent error: {error_msg}")
            
            self.log_execution(input_data, {}, execution_time, 'FAILED', error_msg)
            
            return {
                'status': 'FAILED',
                'error': error_msg,
                'execution_time': execution_time
            }
    
    def _analyze_document(self, content, document_type):
        """Analyze document content"""
        try:
            # Limit content to first 3000 characters for analysis
            content_preview = content[:3000] if len(content) > 3000 else content
            
            prompt = DOCUMENT_ANALYSIS_PROMPT.format(
                document_type=document_type or "Unknown",
                content=content_preview
            )
            
            response = self.llm.generate(
                prompt=prompt,
                system_prompt=PROCESSOR_SYSTEM_PROMPT
            )
            
            if response['success']:
                return response['response']
            else:
                return f"Document analysis failed: {response.get('error', 'Unknown error')}"
                
        except Exception as e:
            logger.error(f"Document analysis error: {str(e)}")
            return f"Error analyzing document: {str(e)}"
    
    def _query_rag(self, query):
        """Query RAG system for relevant context"""
        try:
            # Query with k=4 (retrieve 4 most relevant chunks)
            result = self.rag.query(
                query_text=query,
                collection_name="legal_docs",
                k=4
            )
            return result
            
        except Exception as e:
            logger.error(f"RAG query error: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'answer': None,
                'source_documents': []
            }
    
    def _process_with_llm(self, query, query_intent, brief_analysis, rag_context):
        """Main LLM processing with all context"""
        try:
            # Build comprehensive prompt
            prompt = f"""
User Query: {query}

Query Intent Analysis:
{query_intent if query_intent else 'No intent analysis available'}

Document Analysis:
{brief_analysis if brief_analysis else 'No document provided'}

RAG Context (Legal Knowledge Base):
{rag_context if rag_context else 'No RAG context available'}

Task: Based on all the above information, provide a comprehensive response that:
1. Directly answers the user's legal query
2. References relevant legal information from the context
3. Identifies any required data fields for document generation (if applicable)
4. Provides actionable recommendations or next steps
5. Highlights any potential legal issues or considerations

Be clear, professional, and legally accurate.
"""
            
            response = self.llm.generate(
                prompt=prompt,
                system_prompt=PROCESSOR_SYSTEM_PROMPT
            )
            
            if response['success']:
                return response['response']
            else:
                return f"Processing failed: {response.get('error', 'Unknown error')}"
                
        except Exception as e:
            logger.error(f"LLM processing error: {str(e)}")
            return f"Error processing query: {str(e)}"
    
    def _generate_recommendations(self, query_intent, llm_response):
        """Generate actionable recommendations"""
        try:
            intent_data = query_intent if isinstance(query_intent, dict) else {}
            primary_intent = intent_data.get('primary_intent', 'information_seeking')
            
            recommendations = []
            
            # Based on intent, suggest next steps
            if primary_intent == 'document_generation':
                recommendations.append("Proceed to document generation with Agent 3 (Formator)")
                recommendations.append("Ensure all required data fields are collected")
            elif primary_intent == 'document_analysis':
                recommendations.append("Review the document analysis for key issues")
                recommendations.append("Consider consulting a legal professional for complex matters")
            else:
                recommendations.append("Review the legal information provided")
                recommendations.append("Ask follow-up questions if clarification is needed")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Recommendations generation error: {str(e)}")
            return ["Review the processed information carefully"]
