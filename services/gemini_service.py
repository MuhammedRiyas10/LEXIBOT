"""
Gemini API Service with LangChain integration
"""
import google.generativeai as genai
from django.conf import settings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage
import logging
import json

logger = logging.getLogger(__name__)


class GeminiService:
    """Clean wrapper for Gemini API using LangChain"""
    
    def __init__(self, temperature=None, model=None):
        self.api_key = settings.GEMINI_API_KEY
        self.temperature = temperature or settings.AGENT_TEMPERATURE
        self.model_name = model or settings.GEMINI_MODEL
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # LangChain Chat Model
        self.chat_model = ChatGoogleGenerativeAI(
            model=self.model_name,
            google_api_key=self.api_key,
            temperature=self.temperature,
            convert_system_message_to_human=True
        )
        
        logger.info(f"GeminiService initialized: model={self.model_name}, temp={self.temperature}")
    
    def generate(self, prompt, system_prompt=None):
        """
        Generate response using LangChain
        
        Args:
            prompt: User prompt
            system_prompt: System instructions
            
        Returns:
            dict with success status and response
        """
        try:
            messages = []
            
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            
            messages.append(HumanMessage(content=prompt))
            
            response = self.chat_model.invoke(messages)
            
            return {
                'success': True,
                'response': response.content,
                'metadata': {
                    'model': self.model_name,
                    'temperature': self.temperature
                }
            }
        except Exception as e:
            logger.error(f"Gemini generation error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_json(self, prompt, system_prompt=None):
        """Generate structured JSON response"""
        try:
            json_instruction = "\n\nIMPORTANT: Respond ONLY with valid JSON. No markdown, no explanations."
            full_prompt = prompt + json_instruction
            
            result = self.generate(full_prompt, system_prompt)
            
            if result['success']:
                # Clean and parse JSON
                response_text = result['response'].strip()
                # Remove markdown code blocks if present
                if response_text.startswith('```'):
                    response_text = response_text.split('```')[1]
                    if response_text.startswith('json'):
                        response_text = response_text[4:]
                    response_text = response_text.strip()
                
                try:
                    parsed = json.loads(response_text)
                    result['parsed'] = parsed
                except json.JSONDecodeError as e:
                    logger.warning(f"JSON parse error: {e}. Raw response: {response_text}")
                    result['parsed'] = None
            
            return result
            
        except Exception as e:
            logger.error(f"JSON generation error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
