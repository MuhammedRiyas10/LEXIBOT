"""
Groq API Service with LangChain integration
"""
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage
from django.conf import settings
import logging
import json

logger = logging.getLogger(__name__)


class GroqService:
    """Groq service using LangChain (same pattern as GeminiService)"""
    
    def __init__(self, temperature=None, model=None):
        self.api_key = settings.GROQ_API_KEY
        self.temperature = temperature or settings.AGENT_TEMPERATURE
        self.model_name = model or settings.GROQ_MODEL
        
        # LangChain ChatGroq
        self.chat_model = ChatGroq(
            groq_api_key=self.api_key,
            model_name=self.model_name,
            temperature=self.temperature,
        )
        
        logger.info(f"GroqService initialized: model={self.model_name}, temp={self.temperature}")
    
    def generate(self, prompt, system_prompt=None):
        """
        Generate response using LangChain ChatGroq
        Same interface as GeminiService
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
                    'temperature': self.temperature,
                    'provider': 'groq'
                }
            }
        except Exception as e:
            logger.error(f"Groq API error: {str(e)}")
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
                response_text = result['response'].strip()
                
                if response_text.startswith('```'):
                    response_text = response_text.split('```')[1]
                    if response_text.startswith('json'):
                        response_text = response_text[4:]
                    response_text = response_text.strip()
                
                try:
                    parsed = json.loads(response_text)
                    result['parsed'] = parsed
                except json.JSONDecodeError as e:
                    logger.warning(f"JSON parse error: {e}")
                    result['parsed'] = None
            
            return result
            
        except Exception as e:
            logger.error(f"JSON generation error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
