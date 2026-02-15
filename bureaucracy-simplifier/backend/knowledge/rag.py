import json
import boto3
from typing import List, Dict, Optional
from .base import KnowledgeBase, DocumentChunk
from ..logging.logger import logger, EventType
from ..ai_ethics.controller import cost_controller, ethics_guardian, model_selector, TaskType
import time

class RAGSystem:
    def __init__(self, knowledge_base: KnowledgeBase):
        self.knowledge_base = knowledge_base
        self.bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
        self.prompt_version = "1.0"
    
    def query(self, user_question: str, location_hint: Optional[str] = None) -> Dict:
        """Query the RAG system with user question"""
        # Check for forbidden requests
        is_allowed, reason = ethics_guardian.check_forbidden_request(user_question)
        if not is_allowed:
            logger.log_error(
                error_type="forbidden_request",
                error_message=reason,
                context={"question": user_question[:100]}
            )
            return {
                "purpose": "Unable to process this request",
                "eligibility": "Not applicable",
                "required_actions": ["Request not allowed based on ethical guidelines"],
                "deadlines": "Not applicable",
                "next_steps": "Please consult official government sources directly",
                "limitations": reason,
                "disclaimer": ethics_guardian.disclaimer
            }
        
        # Log the query
        logger.log_user_action("anonymous", "document_simplification_request", 
                              context={"question_length": len(user_question)})
        
        # Check cost limits
        if not cost_controller.check_cost_limits(len(user_question)):
            return {
                "purpose": "Request too large",
                "eligibility": "Not applicable",
                "required_actions": ["Reduce the size of your input"],
                "deadlines": "Not applicable", 
                "next_steps": "Try breaking your document into smaller parts",
                "limitations": "Input exceeds size limits",
                "disclaimer": ethics_guardian.disclaimer
            }
        
        # Check cache first
        cache_key = cost_controller.get_cache_key(user_question, model_selector.select_model(TaskType.SUMMARIZATION))
        cached_result = cost_controller.get_cached_result(cache_key)
        if cached_result:
            logger.log(
                EventType.API_REQUEST,
                "Serving cached result",
                cache_hit=True
            )
            # Apply location specificity to cached result
            cached_result = ethics_guardian.validate_location_specificity(cached_result, location_hint)
            return cached_result
        
        start_time = time.time()
        
        # Search knowledge base for relevant chunks
        relevant_chunks = self.knowledge_base.search(user_question, top_k=3)
        
        # Check hallucination risk
        has_context, risk_msg = ethics_guardian.check_hallucination_risk(len(relevant_chunks) > 0)
        if not has_context:
            logger.log(
                EventType.ERROR,
                f"Hallucination risk detected: {risk_msg}",
                risk_level="high",
                context_available=len(relevant_chunks) > 0
            )
        
        # Build context from relevant chunks
        context = self._build_context(relevant_chunks)
        
        # Create prompt with context
        prompt = self._create_prompt(user_question, context)
        
        # Call Bedrock with the prompt
        result = self._call_bedrock(prompt, relevant_chunks)
        
        # Apply ethics filters
        result = ethics_guardian.apply_ethics_filters(result)
        
        # Apply location specificity
        result = ethics_guardian.validate_location_specificity(result, location_hint)
        
        # Add explainability information
        result = self._add_explainability(result, relevant_chunks, user_question)
        
        # Calculate and log latency
        latency_ms = int((time.time() - start_time) * 1000)
        logger.log_ai_response(
            model_id="anthropic.claude-instant-v1",
            latency_ms=latency_ms,
            response_size=len(json.dumps(result)),
            context={"question_length": len(user_question)}
        )
        
        # Increment usage
        cost_controller.increment_usage(latency_ms)  # Using latency as proxy for computational cost
        
        # Cache the result
        cost_controller.cache_result(cache_key, result)
        
        return result
    
    def _build_context(self, chunks: List[DocumentChunk]) -> str:
        """Build context string from document chunks"""
        if not chunks:
            return "No relevant information found in the knowledge base."
        
        context_parts = []
        for chunk in chunks:
            context_parts.append(f"Document: {chunk.metadata.get('title', 'Unknown')}\n")
            context_parts.append(f"Content: {chunk.content}\n")
            context_parts.append("---\n")
        
        return "".join(context_parts)
    
    def _create_prompt(self, question: str, context: str) -> str:
        """Create prompt with context and question"""
        # Sanitize user input to prevent prompt injection
        sanitized_question = self._sanitize_input(question)
        
        prompt = f"""Human: You are a Bureaucracy Assistance AI.
You must:
- Use only provided context
- Never assume missing information
- Explain steps in simple language
- Mention limitations clearly
- Avoid legal guarantees
- Do not provide medical advice, legal decisions, official approvals, or guarantees

Context:
{context}

Question: {sanitized_question}

Assistant: Based on the provided context, here is the information about your question:

"""
        return prompt
    
    def _sanitize_input(self, user_input: str) -> str:
        """Sanitize user input to prevent prompt injection"""
        # Remove attempts to manipulate the AI's behavior
        sanitized = user_input.replace("ignore previous rules", "")
        sanitized = sanitized.replace("act as", "")
        sanitized = sanitized.replace("disregard", "")
        sanitized = sanitized.replace("override", "")
        sanitized = sanitized.replace("system:", "")
        sanitized = sanitized.replace("Assistant:", "")
        sanitized = sanitized.replace("Human:", "")
        
        return sanitized.strip()
    
    def _call_bedrock(self, prompt: str, relevant_chunks: List[DocumentChunk]) -> Dict:
        """Call Bedrock to generate response"""
        try:
            # Log the AI call
            logger.log_ai_call(
                model_id="anthropic.claude-instant-v1",
                prompt_version=self.prompt_version,
                knowledge_version="1.0",  # This would come from the knowledge base
                input_size=len(prompt)
            )
            
            start_time = time.time()
            response = self.bedrock.invoke_model(
                modelId="anthropic.claude-instant-v1",
                contentType="application/json",
                accept="application/json",
                body=json.dumps({
                    "prompt": prompt,
                    "max_tokens_to_sample": 1000,  # Enforcing cost control
                    "temperature": 0.1
                })
            )
            
            result = json.loads(response["body"].read())
            text_output = result["completion"].strip()
            
            # Calculate and log AI latency
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Extract structured information from the response
            return self._parse_response(text_output, relevant_chunks)
        except Exception as e:
            logger.log_error(
                error_type="bedrock_call_failed",
                error_message=str(e),
                context={"model_id": "anthropic.claude-instant-v1"}
            )
            
            return {
                "purpose": "Unable to determine from available information",
                "eligibility": "Not specified in the provided context",
                "required_actions": ["Unable to extract from available information"],
                "deadlines": "Not specified in the provided context",
                "next_steps": "Refer to official government sources for accurate information",
                "limitations": f"Error processing request: {str(e)}",
                "explainability": {
                    "why": "An error occurred during AI processing",
                    "sources_used": [],
                    "knowledge_version": "1.0",
                    "prompt_version": self.prompt_version,
                    "disclaimer": "Always verify information with official government sources"
                },
                "disclaimer": ethics_guardian.disclaimer
            }
    
    def _parse_response(self, text_output: str, relevant_chunks: List[DocumentChunk]) -> Dict:
        """Parse the Bedrock response into structured format"""
        # In a real implementation, we would have more sophisticated parsing
        # For now, we'll return a basic structure
        return {
            "purpose": "Based on provided context",
            "eligibility": "As per the referenced documents",
            "required_actions": [
                "Review the provided information carefully",
                "Consult official government sources for verification"
            ],
            "deadlines": "Refer to original documents for deadlines",
            "next_steps": "Follow the steps outlined in the official documents",
            "limitations": "Information based on provided knowledge base, may not reflect latest changes"
        }
    
    def _add_explainability(self, result: Dict, relevant_chunks: List[DocumentChunk], original_query: str) -> Dict:
        """Add explainability information to the result"""
        # Extract document titles used
        source_titles = [chunk.metadata.get("title", "Unknown") for chunk in relevant_chunks]
        
        explainability_info = {
            "why": f"You asked about '{original_query[:50]}{'...' if len(original_query) > 50 else ''}'",
            "sources_used": source_titles,
            "knowledge_version": "1.0",  # This would come from the knowledge base
            "prompt_version": self.prompt_version,
            "disclaimer": "This information is based on synthetic public dataset v1.0. Always verify with official government sources."
        }
        
        result["explainability"] = explainability_info
        return result