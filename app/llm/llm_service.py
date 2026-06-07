"""
LLM Service - Integration with language models for query processing.
"""
from typing import Dict, List, Any, Optional
from app.config import settings
import logging
import json

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with LLM APIs."""
    
    def __init__(self):
        self.api_key = settings.openai_api_key
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self.use_local = settings.use_local_llm
    
    def generate_response(self, prompt: str, context: Optional[str] = None) -> str:
        """Generate response from LLM."""
        if self.use_local:
            return self._generate_local_response(prompt, context)
        else:
            return self._generate_openai_response(prompt, context)
    
    def _generate_openai_response(self, prompt: str, context: Optional[str] = None) -> str:
        """Generate response using OpenAI API."""
        try:
            from openai import OpenAI
            
            if not self.api_key:
                logger.warning("OpenAI API key not set, using mock response")
                return self._generate_mock_response(prompt)
            
            client = OpenAI(api_key=self.api_key)
            
            full_prompt = prompt
            if context:
                full_prompt = f"Context:\n{context}\n\nQuestion:\n{prompt}"
            
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that analyzes ERP business data. Provide clear, concise, and accurate answers based on the provided context."},
                    {"role": "user", "content": full_prompt}
                ],
                temperature=self.temperature,
                max_tokens=1000
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {e}")
            return self._generate_mock_response(prompt)
    
    def _generate_local_response(self, prompt: str, context: Optional[str] = None) -> str:
        """Generate response using local LLM (placeholder for local model integration)."""
        # This would integrate with local models like Ollama, Llama.cpp, etc.
        logger.info("Using local LLM (not implemented, using mock)")
        return self._generate_mock_response(prompt)
    
    def _generate_mock_response(self, prompt: str) -> str:
        """Generate a mock response when LLM is unavailable."""
        return f"Mock response for: {prompt[:50]}... (LLM service not configured)"
    
    def analyze_data(self, data: str, question: str) -> str:
        """Analyze data and answer a question about it."""
        prompt = f"""Based on the following ERP data, please answer this question: {question}

Data:
{data}

Please provide a clear, concise answer with relevant numbers and insights."""
        
        return self.generate_response(prompt)
    
    def summarize_data(self, data: str) -> str:
        """Generate a summary of the data."""
        prompt = f"""Please provide a concise summary of the following ERP data, highlighting key insights, trends, and important information:

{data}"""
        
        return self.generate_response(prompt)
    
    def extract_insights(self, data: str) -> Dict[str, Any]:
        """Extract structured insights from data."""
        prompt = f"""Analyze the following ERP data and extract key insights in JSON format with the following structure:
{{
    "key_metrics": ["metric1", "metric2"],
    "trends": ["trend1", "trend2"],
    "issues": ["issue1", "issue2"],
    "recommendations": ["rec1", "rec2"]
}}

Data:
{data}

Return only valid JSON."""
        
        response = self.generate_response(prompt)
        
        try:
            # Try to extract JSON from response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                return json.loads(json_str)
        except:
            pass
        
        # Fallback to structured text response
        return {
            "key_metrics": [],
            "trends": [],
            "issues": [],
            "recommendations": [],
            "raw_response": response
        }
