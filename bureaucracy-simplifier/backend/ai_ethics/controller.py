import json
import time
from typing import Dict, Any, Optional, Tuple
from enum import Enum
from ..logging.logger import logger, EventType

class ModelType(Enum):
    SUMMARY = "summary"
    CLASSIFICATION = "classification"
    STEP_EXTRACTION = "step_extraction"
    TRANSLATION = "translation"
    VALIDATION = "validation"

class TaskType(Enum):
    SUMMARIZATION = "summarization"
    CLASSIFICATION = "classification"
    STEP_EXTRACTION = "step_extraction"
    TRANSLATION = "translation"
    VALIDATION = "validation"

class AICostController:
    """Manages cost control for AI operations"""
    
    def __init__(self):
        # Cost control parameters
        self.max_tokens_per_request = 1000
        self.max_docs_per_upload = 5
        self.max_retries = 3
        self.cache_ttl_seconds = 3600  # 1 hour
        self.rate_limit_requests_per_minute = 10
        
        # Track usage
        self.request_count = 0
        self.token_count = 0
        self.start_time = time.time()
        
        # Simple cache
        self.result_cache = {}
    
    def check_cost_limits(self, input_size: int, num_tokens: Optional[int] = None) -> bool:
        """Check if the request is within cost limits"""
        # Check token limit
        if num_tokens and num_tokens > self.max_tokens_per_request:
            logger.log(
                EventType.ERROR,
                f"Request exceeds token limit: {num_tokens}/{self.max_tokens_per_request}",
                token_limit=self.max_tokens_per_request,
                requested_tokens=num_tokens
            )
            return False
        
        # Check input size (roughly correlates to tokens)
        if input_size > self.max_tokens_per_request * 4:  # Rough estimate: 4 chars per token
            logger.log(
                EventType.ERROR,
                f"Request exceeds size limit: {input_size}",
                size_limit=self.max_tokens_per_request * 4,
                input_size=input_size
            )
            return False
        
        return True
    
    def increment_usage(self, tokens_used: int = 0):
        """Increment usage counters"""
        self.token_count += tokens_used
        self.request_count += 1
    
    def get_cache_key(self, input_text: str, model_type: ModelType) -> str:
        """Generate a cache key for the input"""
        import hashlib
        cache_input = f"{input_text}_{model_type.value}"
        return hashlib.md5(cache_input.encode()).hexdigest()
    
    def get_cached_result(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached result if available and not expired"""
        if cache_key in self.result_cache:
            result, timestamp = self.result_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl_seconds:
                logger.log(
                    EventType.API_REQUEST,
                    "Cache hit for AI request",
                    cache_key=cache_key
                )
                return result
            else:
                # Remove expired cache entry
                del self.result_cache[cache_key]
        
        return None
    
    def cache_result(self, cache_key: str, result: Dict[str, Any]):
        """Cache the result"""
        self.result_cache[cache_key] = (result, time.time())

class AIEthicsGuardian:
    """Enforces ethical guidelines for AI operations"""
    
    def __init__(self):
        self.forbidden_topics = [
            "legal decision",
            "medical advice", 
            "official approval",
            "guarantee",
            "certification",
            "authorization"
        ]
        
        self.disclaimer = (
            "This tool assists understanding. It does not replace official advice. "
            "Always verify information with official government sources."
        )
    
    def check_forbidden_request(self, input_text: str) -> Tuple[bool, str]:
        """Check if the request asks for forbidden actions"""
        input_lower = input_text.lower()
        
        for forbidden_topic in self.forbidden_topics:
            if forbidden_topic in input_lower:
                return False, f"Request contains forbidden topic: {forbidden_topic}"
        
        return True, "Request is acceptable"
    
    def apply_ethics_filters(self, ai_response: Dict[str, Any]) -> Dict[str, Any]:
        """Apply ethics filters to AI response"""
        # Ensure disclaimer is present
        if "disclaimer" not in ai_response:
            ai_response["disclaimer"] = self.disclaimer
        
        # Add ethics information
        ai_response["ethics_compliance"] = {
            "follows_guidelines": True,
            "no_legal_advice": True,
            "verification_required": True
        }
        
        return ai_response
    
    def check_hallucination_risk(self, context_available: bool, confidence_score: Optional[float] = None) -> Tuple[bool, str]:
        """Check for potential hallucination risk"""
        if not context_available:
            return False, "No context available - high hallucination risk"
        
        if confidence_score and confidence_score < 0.5:
            return False, f"Low confidence score: {confidence_score}"
        
        return True, "Acceptable hallucination risk"
    
    def validate_location_specificity(self, ai_response: Dict[str, Any], location_hint: Optional[str] = None) -> Dict[str, Any]:
        """Add location-specific warnings if needed"""
        if not location_hint:
            # Add warning about regional variations
            warning = "Note: Government procedures may vary by state/region. Verify with local authorities."
            if "warnings" not in ai_response:
                ai_response["warnings"] = []
            if warning not in ai_response["warnings"]:
                ai_response["warnings"].append(warning)
        
        return ai_response

class ModelSelector:
    """Selects appropriate model for each task"""
    
    def __init__(self):
        # Map tasks to recommended model types
        self.task_to_model_map = {
            TaskType.SUMMARIZATION: ModelType.SUMMARY,
            TaskType.CLASSIFICATION: ModelType.CLASSIFICATION,
            TaskType.STEP_EXTRACTION: ModelType.STEP_EXTRACTION,
            TaskType.TRANSLATION: ModelType.TRANSLATION,
            TaskType.VALIDATION: ModelType.VALIDATION
        }
    
    def select_model(self, task: TaskType) -> ModelType:
        """Select the appropriate model for the given task"""
        return self.task_to_model_map.get(task, ModelType.SUMMARY)  # Default to summary

# Global instances
cost_controller = AICostController()
ethics_guardian = AIEthicsGuardian()
model_selector = ModelSelector()