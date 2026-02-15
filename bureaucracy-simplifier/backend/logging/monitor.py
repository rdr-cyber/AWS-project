import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from .logger import logger, EventType

class MetricType(Enum):
    JOB_FAILURE_RATE = "job_failure_rate"
    AVG_PROCESSING_TIME = "avg_processing_time"
    AI_LATENCY = "ai_latency"
    QUEUE_DEPTH = "queue_depth"
    UPLOAD_ERRORS = "upload_errors"
    API_RESPONSE_TIME = "api_response_time"

class Monitor:
    def __init__(self):
        self.metrics: Dict[MetricType, List[Dict[str, Any]]] = {
            MetricType.JOB_FAILURE_RATE: [],
            MetricType.AVG_PROCESSING_TIME: [],
            MetricType.AI_LATENCY: [],
            MetricType.QUEUE_DEPTH: [],
            MetricType.UPLOAD_ERRORS: [],
            MetricType.API_RESPONSE_TIME: []
        }
        self.alert_thresholds = {
            MetricType.JOB_FAILURE_RATE: 0.1,  # 10%
            MetricType.AVG_PROCESSING_TIME: 30000,  # 30 seconds
            MetricType.AI_LATENCY: 10000,  # 10 seconds
            MetricType.QUEUE_DEPTH: 100,  # 100 items
            MetricType.UPLOAD_ERRORS: 0.05,  # 5%
            MetricType.API_RESPONSE_TIME: 5000  # 5 seconds
        }
    
    def record_metric(self, metric_type: MetricType, value: float, timestamp: Optional[datetime] = None, **context):
        """Record a metric value"""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        metric_record = {
            "timestamp": timestamp.isoformat(),
            "value": value,
            "context": context
        }
        
        self.metrics[metric_type].append(metric_record)
        
        # Check if this triggers an alert
        self._check_alerts(metric_type, value)
    
    def _check_alerts(self, metric_type: MetricType, value: float):
        """Check if a metric value crosses alert thresholds"""
        threshold = self.alert_thresholds.get(metric_type)
        if threshold is not None and value > threshold:
            logger.log(
                EventType.ERROR,
                f"ALERT: {metric_type.value} exceeded threshold ({value} > {threshold})",
                metric_type=metric_type.value,
                value=value,
                threshold=threshold
            )
    
    def get_average(self, metric_type: MetricType, window_minutes: int = 5) -> Optional[float]:
        """Get average value for a metric in the last N minutes"""
        cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
        recent_values = [
            record["value"] for record in self.metrics[metric_type]
            if datetime.fromisoformat(record["timestamp"]) >= cutoff
        ]
        
        if not recent_values:
            return None
        
        return sum(recent_values) / len(recent_values)
    
    def get_failure_rate(self, window_minutes: int = 5) -> float:
        """Calculate job failure rate in the last N minutes"""
        cutoff = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        all_jobs = [
            record for record in self.metrics[MetricType.AVG_PROCESSING_TIME]
            if datetime.fromisoformat(record["timestamp"]) >= cutoff
        ]
        
        failed_jobs = [
            record for record in all_jobs
            if record["context"].get("status") == "FAILED"
        ]
        
        if not all_jobs:
            return 0.0
        
        return len(failed_jobs) / len(all_jobs)
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a system health check"""
        avg_processing_time = self.get_average(MetricType.AVG_PROCESSING_TIME)
        avg_ai_latency = self.get_average(MetricType.AI_LATENCY)
        failure_rate = self.get_failure_rate()
        
        health_status = {
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                "avg_processing_time_ms": avg_processing_time,
                "avg_ai_latency_ms": avg_ai_latency,
                "failure_rate": failure_rate,
                "queue_depth": len(self.metrics[MetricType.QUEUE_DEPTH]),
                "system_status": "healthy" if failure_rate < 0.1 else "unhealthy"
            }
        }
        
        logger.log_system_health(
            "health_check",
            1.0 if health_status["checks"]["system_status"] == "healthy" else 0.0,
            "binary",
            context=health_status["checks"]
        )
        
        return health_status

# Global monitor instance
monitor = Monitor()