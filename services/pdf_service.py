"""
PDF processing service
"""
from PyPDF2 import PdfReader
from langchain.schema import Document
import logging

logger = logging.getLogger(__name__)


class PDFService:
    """Handle PDF document processing"""
    
    @staticmethod
    def extract_text(pdf_path):
        """Extract text from PDF file"""
        try:
            reader = PdfReader(pdf_path)
            text = ""
            
            for page in reader.pages:
                text += page.extract_text() + "\n"
            
            return {
                'success': True,
                'text': text.strip(),
                'page_count': len(reader.pages),
                'metadata': {
                    'pages': len(reader.pages)
                }
            }
        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
            
    @staticmethod
    def extract_images_for_ocr(pdf_path):
        """
        Placeholder for converting PDF pages to images for OCR.
        Requires pdf2image or similar.
        """
        # TODO: Implement PDF to Image conversion
        return []

    
    @staticmethod
    def to_langchain_documents(pdf_path):
        """Convert PDF to LangChain Document objects for RAG"""
        result = PDFService.extract_text(pdf_path)
        
        if result['success']:
            return [Document(
                page_content=result['text'],
                metadata={
                    'source': pdf_path,
                    'page_count': result['page_count']
                }
            )]
        return []
