"""
Prompt Builder - Constructs prompts for LLM queries.
"""
from typing import Dict, List, Any, Optional
from app.preprocessing.transformer import DataTransformer


class PromptBuilder:
    """Builds prompts for LLM interactions."""
    
    @staticmethod
    def build_query_prompt(query: str, data: str, context: Optional[str] = None) -> str:
        """Build a prompt for answering a query about data."""
        prompt = f"""You are an ERP data analyst. Answer the following question based on the provided data.

Question: {query}

ERP Data:
{data}
"""
        if context:
            prompt += f"\nAdditional Context:\n{context}\n"
        
        prompt += """
Please provide:
1. A direct answer to the question
2. Relevant numbers and statistics
3. Key insights or patterns if applicable
4. Any important caveats or limitations

Format your response in a clear, professional manner."""
        
        return prompt
    
    @staticmethod
    def build_summary_prompt(data: str, entity_type: str) -> str:
        """Build a prompt for summarizing data."""
        prompt = f"""Summarize the following {entity_type} data from the ERP system.

Data:
{data}

Provide a concise summary that includes:
1. Total count/volume
2. Key metrics and statistics
3. Notable patterns or trends
4. Any issues or concerns
5. Top items (if applicable)"""
        
        return prompt
    
    @staticmethod
    def build_analysis_prompt(data: str, analysis_type: str = "general") -> str:
        """Build a prompt for data analysis."""
        prompt = f"""Analyze the following ERP data and provide insights.

Data:
{data}

Analysis Type: {analysis_type}

Please provide:
1. Key metrics and KPIs
2. Trends and patterns
3. Potential issues or anomalies
4. Recommendations for improvement
5. Comparative analysis (if applicable)"""
        
        return prompt
    
    @staticmethod
    def build_insight_extraction_prompt(data: str) -> str:
        """Build a prompt for extracting structured insights."""
        prompt = f"""Extract key insights from the following ERP data and return them in a structured format.

Data:
{data}

Return a JSON object with the following structure:
{{
    "key_metrics": ["metric1", "metric2"],
    "trends": ["trend1", "trend2"],
    "issues": ["issue1", "issue2"],
    "recommendations": ["recommendation1", "recommendation2"],
    "summary": "Brief summary text"
}}

Only return valid JSON."""
        
        return prompt
