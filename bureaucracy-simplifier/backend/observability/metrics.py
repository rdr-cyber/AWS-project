import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from collections import defaultdict
from threading import Lock

class MetricType(Enum):
    TOTAL_USERS = "total_users"
    DOCUMENTS_PROCESSED = "documents_processed"
    JOBS_SUCCESS_RATE = "jobs_success_rate"
    AVG_PROCESSING_TIME = "avg_processing_time"
    QUEUE_DEPTH = "queue_depth"
    REQUESTS_SERVED = "requests_served"
    CONTEXT_HIT_RATE = "context_hit_rate"
    REFUSAL_RATE = "refusal_rate"
    AVG_TOKEN_USAGE = "avg_token_usage"
    ISSUES_DETECTED = "issues_detected"
    STEPS_GENERATED = "steps_generated"

class MetricsCollector:
    def __init__(self):
        self.metrics: Dict[MetricType, List[Dict[str, Any]]] = {
            MetricType.TOTAL_USERS: [],
            MetricType.DOCUMENTS_PROCESSED: [],
            MetricType.JOBS_SUCCESS_RATE: [],
            MetricType.AVG_PROCESSING_TIME: [],
            MetricType.QUEUE_DEPTH: [],
            MetricType.REQUESTS_SERVED: [],
            MetricType.CONTEXT_HIT_RATE: [],
            MetricType.REFUSAL_RATE: [],
            MetricType.AVG_TOKEN_USAGE: [],
            MetricType.ISSUES_DETECTED: [],
            MetricType.STEPS_GENERATED: []
        }
        self.lock = Lock()
    
    def record_metric(self, metric_type: MetricType, value: float, timestamp: Optional[datetime] = None, **context):
        """Record a metric value"""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        with self.lock:
            metric_record = {
                "timestamp": timestamp.isoformat(),
                "value": value,
                "context": context
            }
            
            self.metrics[metric_type].append(metric_record)
    
    def get_latest_value(self, metric_type: MetricType) -> Optional[float]:
        """Get the latest value for a metric"""
        with self.lock:
            if not self.metrics[metric_type]:
                return None
            return self.metrics[metric_type][-1]["value"]
    
    def get_average(self, metric_type: MetricType, window_minutes: int = 5) -> Optional[float]:
        """Get average value for a metric in the last N minutes"""
        with self.lock:
            cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
            recent_values = [
                record["value"] for record in self.metrics[metric_type]
                if datetime.fromisoformat(record["timestamp"]) >= cutoff
            ]
            
            if not recent_values:
                return None
            
            return sum(recent_values) / len(recent_values)
    
    def get_sum(self, metric_type: MetricType, window_minutes: int = 5) -> float:
        """Get sum of values for a metric in the last N minutes"""
        with self.lock:
            cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
            recent_values = [
                record["value"] for record in self.metrics[metric_type]
                if datetime.fromisoformat(record["timestamp"]) >= cutoff
            ]
            
            return sum(recent_values)
    
    def get_time_series(self, metric_type: MetricType, window_hours: int = 24) -> List[Dict[str, Any]]:
        """Get time series data for a metric"""
        with self.lock:
            cutoff = datetime.utcnow() - timedelta(hours=window_hours)
            return [
                record for record in self.metrics[metric_type]
                if datetime.fromisoformat(record["timestamp"]) >= cutoff
            ]
    
    def get_dashboard_metrics(self) -> Dict[str, Any]:
        """Get all metrics for the dashboard"""
        with self.lock:
            return {
                "total_users": self.get_latest_value(MetricType.TOTAL_USERS) or 0,
                "documents_processed": self.get_latest_value(MetricType.DOCUMENTS_PROCESSED) or 0,
                "jobs_success_rate": self.get_average(MetricType.JOBS_SUCCESS_RATE) or 0.0,
                "avg_processing_time": self.get_average(MetricType.AVG_PROCESSING_TIME) or 0.0,
                "queue_depth": self.get_latest_value(MetricType.QUEUE_DEPTH) or 0,
                "requests_served": self.get_sum(MetricType.REQUESTS_SERVED, 60),  # Last hour
                "context_hit_rate": self.get_average(MetricType.CONTEXT_HIT_RATE) or 0.0,
                "refusal_rate": self.get_average(MetricType.REFUSAL_RATE) or 0.0,
                "avg_token_usage": self.get_average(MetricType.AVG_TOKEN_USAGE) or 0.0,
                "issues_detected": self.get_sum(MetricType.ISSUES_DETECTED, 60),  # Last hour
                "steps_generated": self.get_sum(MetricType.STEPS_GENERATED, 60)  # Last hour
            }

# Global metrics collector instance
metrics_collector = MetricsCollector()