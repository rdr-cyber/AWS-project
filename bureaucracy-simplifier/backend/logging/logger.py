import json
import time
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional

class EventType(Enum):
    API_REQUEST = "api_request"
    JOB_CREATED = "job_created"
    JOB_STARTED = "job_started"
    JOB_COMPLETED = "job_completed"
    JOB_FAILED = "job_failed"
    AI_CALL = "ai_call"
    AI_RESPONSE = "ai_response"
    USER_ACTION = "user_action"
    ERROR = "error"
    SYSTEM_HEALTH = "system_health"

class Logger:
    def __init__(self, service_name: str = "bureaucracy-simplifier"):
        self.service_name = service_name
    
    def log(self, event_type: EventType, message: str, **kwargs):
        """Log an event with structured data"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "service_name": self.service_name,
            "event_type": event_type.value,
            "message": message,
            **kwargs
        }
        
        # Print to stdout so CloudWatch captures it
        print(json.dumps(log_entry))
    
    def log_api_request(self, method: str, path: str, user_id: Optional[str] = None, 
                       ip_address: Optional[str] = None, latency_ms: Optional[int] = None):
        """Log API request details"""
        self.log(
            EventType.API_REQUEST,
            f"API {method} {path} request",
            method=method,
            path=path,
            user_id=user_id,
            ip_address=ip_address,
            latency_ms=latency_ms
        )
    
    def log_job_event(self, job_id: str, event_type: EventType, status: Optional[str] = None, 
                     error: Optional[str] = None, **kwargs):
        """Log job lifecycle events"""
        message = f"Job {job_id} {event_type.value}"
        if status:
            message += f" - {status}"
        
        self.log(
            event_type,
            message,
            job_id=job_id,
            status=status,
            error=error,
            **kwargs
        )
    
    def log_ai_call(self, model_id: str, prompt_version: str, knowledge_version: str, 
                   input_size: int, **kwargs):
        """Log AI call details"""
        self.log(
            EventType.AI_CALL,
            f"AI call to {model_id}",
            model_id=model_id,
            prompt_version=prompt_version,
            knowledge_version=knowledge_version,
            input_size=input_size,
            **kwargs
        )
    
    def log_ai_response(self, model_id: str, latency_ms: int, response_size: int, 
                       confidence: Optional[float] = None, **kwargs):
        """Log AI response details"""
        self.log(
            EventType.AI_RESPONSE,
            f"AI response from {model_id}",
            model_id=model_id,
            latency_ms=latency_ms,
            response_size=response_size,
            confidence=confidence,
            **kwargs
        )
    
    def log_error(self, error_type: str, error_message: str, traceback: Optional[str] = None, 
                 context: Optional[Dict[str, Any]] = None):
        """Log error details"""
        self.log(
            EventType.ERROR,
            f"{error_type}: {error_message}",
            error_type=error_type,
            error_message=error_message,
            traceback=traceback,
            context=context
        )
    
    def log_user_action(self, user_id: str, action: str, document_type: Optional[str] = None, 
                       job_id: Optional[str] = None, **kwargs):
        """Log user actions"""
        self.log(
            EventType.USER_ACTION,
            f"User {user_id} performed {action}",
            user_id=user_id,
            action=action,
            document_type=document_type,
            job_id=job_id,
            **kwargs
        )
    
    def log_system_health(self, metric_name: str, value: float, unit: str = "", 
                         threshold: Optional[float] = None, **kwargs):
        """Log system health metrics"""
        self.log(
            EventType.SYSTEM_HEALTH,
            f"Health metric: {metric_name}",
            metric_name=metric_name,
            value=value,
            unit=unit,
            threshold=threshold,
            **kwargs
        )

# Global logger instance
logger = Logger()