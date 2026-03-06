"""
Agent 1: Query Analyzer
Analyzes user queries and extracts information from documents
"""
from .base_agent import BaseAgent
from services.pdf_service import PDFService
from services.ocr_service import OCRService
from .prompts import QUERY_ANALYZER_SYSTEM_PROMPT, INTENT_ANALYSIS_PROMPT, MISSING_INFO_PROMPT
import time
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# Dynamic LLM Service Import (Groq or Gemini)
if settings.USE_GROQ:
    from services.groq_service import GroqService as LLMService
    logger.info("QueryAnalyzerAgent will use Groq")
else:
    from services.gemini_service import GeminiService as LLMService
    logger.info("QueryAnalyzerAgent will use Gemini")


class QueryAnalyzerAgent(BaseAgent):
    """
    Agent 1: Analyzes queries and processes documents
    Handles: PDF, TEXT, IMAGE document types
    """
    
    def __init__(self, temperature=0.7):
        super().__init__("Query Analyzer Agent", temperature)
        self.llm = LLMService(temperature=temperature)
        logger.info("QueryAnalyzerAgent initialized")
    
    def execute(self, input_data):
        """
        Main execution method
        
        Args:
            input_data (dict): {
                'query': str,
                'document': Django File object (optional)
            }
            
        Returns:
            dict: Analysis results
        """
        start_time = time.time()
        
        try:
            query = input_data.get('query', '')
            document = input_data.get('document', None)
            
            logger.info(f"QueryAnalyzer executing for query: {query[:50]}...")
            
            result = {
                'query': query,
                'document_type': None,
                'extracted_content': None,
                'query_intent': None,
                'metadata': {},
                'status': 'SUCCESS'
            }
            
            # Step 1: Analyze query intent
            intent_result = self._analyze_intent(query)
            if intent_result:
                result['query_intent'] = intent_result
            
            # Step 2: Process document if provided
            if document:
                doc_result = self._process_document(document)
                result.update(doc_result)
            
            execution_time = time.time() - start_time
            result['execution_time'] = execution_time
            
            self.log_execution(input_data, result, execution_time, 'SUCCESS')
            
            logger.info(f"QueryAnalyzer completed in {execution_time:.2f}s")
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"QueryAnalyzer error: {error_msg}")
            
            self.log_execution(input_data, {}, execution_time, 'FAILED', error_msg)
            
            return {
                'status': 'FAILED',
                'error': error_msg,
                'execution_time': execution_time
            }
    
    def _analyze_intent(self, query):
        """Analyze query intent using LLM (Groq or Gemini)"""
        try:
            prompt = INTENT_ANALYSIS_PROMPT.format(query=query)
            
            response = self.llm.generate_json(
                prompt=prompt,
                system_prompt=QUERY_ANALYZER_SYSTEM_PROMPT
            )
            
            if response['success'] and response.get('parsed'):
                return response['parsed']
            else:
                # Fallback to raw response
                return {'raw_response': response.get('response', '')}
                
        except Exception as e:
            logger.error(f"Intent analysis error: {str(e)}")
            return None

    def analyze_requirements(self, query, document_type, context=""):
        """
        Analyze if any required fields are missing for the document type.
        returns: { 'is_complete': bool, 'missing_fields': [] }
        """
        try:
            logger.info(f"Analyzing requirements for {document_type}")
            prompt = MISSING_INFO_PROMPT.format(
                query=query,
                document_type=document_type,
                context=context
            )
            
            response = self.llm.generate_json(
                prompt=prompt,
                system_prompt=QUERY_ANALYZER_SYSTEM_PROMPT
            )
            
            if response['success'] and response.get('parsed'):
                return response['parsed']
            else:
                logger.warning("Failed to parse requirements analysis JSON")
                return {'is_complete': True, 'missing_fields': []} # Fail open to avoid blocking
                
        except Exception as e:
            logger.error(f"Requirements analysis error: {str(e)}")
            return {'is_complete': True, 'missing_fields': []}

    
    def _process_document(self, document):
        """Process uploaded document based on type"""
        try:
            doc_path = None
            
            # Handle different document types
            if isinstance(document, str):
                doc_path = document
                filename = document.split('/')[-1]
            elif hasattr(document, 'path'):
                # Django FieldFile or temporary file with path
                doc_path = document.path
                filename = document.name
            else:
                # InMemoryUploadedFile or similar without path
                # We need to save it temporarily
                import os
                import tempfile
                from django.core.files.storage import default_storage
                
                logger.warning("Received document without path. Saving to temp file.")
                
                # Create a temp file
                fd, temp_path = tempfile.mkstemp()
                with os.fdopen(fd, 'wb') as tmp:
                    for chunk in document.chunks():
                        tmp.write(chunk)
                doc_path = temp_path
                filename = document.name
            
            file_extension = filename.split('.')[-1].lower()
            
            logger.info(f"Processing document: {filename} at {doc_path} (Type: {file_extension})")
            
            result = {
                'document_type': None,
                'extracted_content': None,
                'metadata': {}
            }

            
            # PDF Processing
            if file_extension == 'pdf':
                result['document_type'] = 'PDF'
                pdf_result = PDFService.extract_text(doc_path)
                
                if pdf_result['success'] and pdf_result['text'] and len(pdf_result['text'].strip()) > 50:
                    result['extracted_content'] = pdf_result['text']
                    result['metadata']['page_count'] = pdf_result['page_count']
                else:
                    # Fallback to OCR if text extraction failed or returned too little text (scanned PDF)
                    logger.warning(f"PDF extraction yielded empty/low text. Attempting OCR for {doc_path}")
                    # Note: Ideally we'd convert PDF to image here. 
                    # For now, let's report the error or try a 'force_ocr' flag if PDFService supports it.
                    # Since PDFService doesn't have OCR built-in yet, we'll mark it as failed text extraction but try to recover.
                    result['metadata']['error'] = pdf_result.get('error', 'Empty text content - possibly scanned')
                    result['metadata']['needs_ocr'] = True

            
            # Image Processing (OCR)
            elif file_extension in ['png', 'jpg', 'jpeg']:
                result['document_type'] = 'IMAGE'
                ocr_result = OCRService.extract_text(doc_path)
                
                if ocr_result['success']:
                    result['extracted_content'] = ocr_result['text']
                    result['metadata']['ocr_confidence'] = ocr_result['confidence']
                else:
                    result['metadata']['error'] = ocr_result['error']
            
            # Text Processing
            elif file_extension == 'txt':
                result['document_type'] = 'TEXT'
                with open(doc_path, 'r', encoding='utf-8') as f:
                    result['extracted_content'] = f.read()
            
            return result
            
        except Exception as e:
            logger.error(f"Document processing error: {str(e)}")
            return {
                'document_type': 'UNKNOWN',
                'extracted_content': None,
                'metadata': {'error': str(e)}
            }
