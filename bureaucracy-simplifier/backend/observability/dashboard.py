import json
from datetime import datetime
from typing import Dict, Any
from ..logging.logger import logger, EventType
from ..observability.metrics import metrics_collector, MetricType

class DashboardAPI:
    def __init__(self):
        pass
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get dashboard metrics data"""
        # Log dashboard access
        logger.log(
            EventType.USER_ACTION,
            "Judge dashboard accessed",
            action="dashboard_view"
        )
        
        # Get current metrics
        dashboard_data = metrics_collector.get_dashboard_metrics()
        
        # Add additional computed metrics
        dashboard_data["system_health"] = self._calculate_system_health(dashboard_data)
        dashboard_data["trend_indicators"] = self._calculate_trends()
        dashboard_data["explainability_info"] = self._get_explainability_info()
        
        return dashboard_data
    
    def _calculate_system_health(self, metrics: Dict[str, Any]) -> str:
        """Calculate overall system health indicator"""
        # Define health criteria
        success_rate = metrics.get("jobs_success_rate", 0)
        avg_time = metrics.get("avg_processing_time", 0)
        refusal_rate = metrics.get("refusal_rate", 0)
        
        # Health calculation logic
        if success_rate >= 0.9 and avg_time < 5000 and refusal_rate < 0.2:
            return "healthy"
        elif success_rate >= 0.7 and avg_time < 10000 and refusal_rate < 0.4:
            return "degraded"
        else:
            return "unhealthy"
    
    def _calculate_trends(self) -> Dict[str, str]:
        """Calculate trend indicators"""
        # Get recent data points
        processing_times = metrics_collector.get_time_series(MetricType.AVG_PROCESSING_TIME, 24)  # Last 24 hours
        success_rates = metrics_collector.get_time_series(MetricType.JOBS_SUCCESS_RATE, 24)
        
        trends = {}
        
        # Calculate processing time trend
        if len(processing_times) > 1:
            recent_avg = sum([pt["value"] for pt in processing_times[-5:]]) / min(5, len(processing_times[-5:]))
            older_avg = sum([pt["value"] for pt in processing_times[:5]]) / min(5, len(processing_times[:5]))
            
            if recent_avg > older_avg * 1.1:
                trends["processing_time"] = "increasing"
            elif recent_avg < older_avg * 0.9:
                trends["processing_time"] = "decreasing"
            else:
                trends["processing_time"] = "stable"
        else:
            trends["processing_time"] = "insufficient_data"
        
        # Calculate success rate trend
        if len(success_rates) > 1:
            recent_avg = sum([sr["value"] for sr in success_rates[-5:]]) / min(5, len(success_rates[-5:]))
            older_avg = sum([sr["value"] for sr in success_rates[:5]]) / min(5, len(success_rates[:5]))
            
            if recent_avg > older_avg:
                trends["success_rate"] = "improving"
            elif recent_avg < older_avg:
                trends["success_rate"] = "declining"
            else:
                trends["success_rate"] = "stable"
        else:
            trends["success_rate"] = "insufficient_data"
        
        return trends
    
    def _get_explainability_info(self) -> Dict[str, str]:
        """Get explainability information for the dashboard"""
        return {
            "how_decisions_are_made": (
                "Our system uses Retrieval-Augmented Generation (RAG) to combine user queries "
                "with our knowledge base of government document samples. The AI model (Anthropic Claude) "
                "then generates simplified explanations based only on the retrieved context."
            ),
            "what_data_is_used": (
                "We use only public government document samples and synthetic datasets based on "
                "official guidelines. No personal data or real government documents are stored permanently."
            ),
            "what_ai_cannot_do": (
                "Our AI cannot provide legal advice, make official decisions, guarantee accuracy of "
                "information, or replace official government processes. It serves only as a "
                "simplification aid for understanding complex bureaucratic language."
            ),
            "limitations": (
                "The system relies on the quality and coverage of our knowledge base. "
                "Information may not reflect the latest policy changes. All results should be "
                "verified with official government sources."
            )
        }

# Global dashboard API instance
dashboard_api = DashboardAPI()