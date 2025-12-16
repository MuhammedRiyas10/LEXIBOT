"""
OCR service for image processing
"""
import pytesseract
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class OCRService:
    """Handle image OCR processing"""
    
    @staticmethod
    def extract_text(image_path):
        """Extract text from image using Tesseract"""
        try:
            image = Image.open(image_path)
            
            # Convert to grayscale for better OCR
            image = image.convert('L')
            
            # Extract text
            text = pytesseract.image_to_string(image)
            
            confidence = 'high' if len(text.strip()) > 50 else 'low'
            
            return {
                'success': True,
                'text': text.strip(),
                'confidence': confidence,
                'metadata': {
                    'image_size': image.size
                }
            }
        except Exception as e:
            logger.error(f"OCR extraction error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
