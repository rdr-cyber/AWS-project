import json
import time
from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass

class NotificationType(Enum):
    JOB_COMPLETED = "job_completed"
    MISSING_INFO = "missing_info"
    PROCESSING_DELAY = "processing_delay"
    FAILURE = "failure"
    NEEDS_ATTENTION = "needs_attention"

class Status(Enum):
    UPLOADED = "uploaded"
    IN_REVIEW = "in_review"
    PROCESSING = "processing"
    READY = "ready"
    NEEDS_ATTENTION = "needs_attention"
    FAILED = "failed"

@dataclass
class Notification:
    id: str
    user_id: str
    type: NotificationType
    message: str
    timestamp: datetime
    job_id: Optional[str] = None
    read: bool = False

class NotificationManager:
    def __init__(self):
        self.notifications: List[Notification] = []
    
    def create_notification(self, user_id: str, notification_type: NotificationType, 
                          message: str, job_id: Optional[str] = None) -> Notification:
        """Create a new notification"""
        notification = Notification(
            id=f"notif_{int(time.time())}_{len(self.notifications)}",
            user_id=user_id,
            type=notification_type,
            message=message,
            timestamp=datetime.utcnow(),
            job_id=job_id
        )
        
        self.notifications.append(notification)
        return notification
    
    def get_unread_notifications(self, user_id: str) -> List[Notification]:
        """Get all unread notifications for a user"""
        return [n for n in self.notifications if n.user_id == user_id and not n.read]
    
    def mark_as_read(self, notification_id: str):
        """Mark a notification as read"""
        for notification in self.notifications:
            if notification.id == notification_id:
                notification.read = True
                break
    
    def get_recent_notifications(self, user_id: str, limit: int = 10) -> List[Notification]:
        """Get recent notifications for a user"""
        user_notifs = [n for n in self.notifications if n.user_id == user_id]
        # Sort by timestamp, newest first
        user_notifs.sort(key=lambda x: x.timestamp, reverse=True)
        return user_notifs[:limit]

class StatusTracker:
    def __init__(self):
        self.job_statuses: Dict[str, Dict] = {}
    
    def update_status(self, job_id: str, status: Status, message: str = ""):
        """Update the status of a job"""
        if job_id not in self.job_statuses:
            self.job_statuses[job_id] = {
                "created_at": datetime.utcnow(),
                "status_history": []
            }
        
        status_update = {
            "status": status.value,
            "timestamp": datetime.utcnow(),
            "message": message
        }
        
        self.job_statuses[job_id]["current_status"] = status.value
        self.job_statuses[job_id]["updated_at"] = datetime.utcnow()
        self.job_statuses[job_id]["status_history"].append(status_update)
    
    def get_status(self, job_id: str) -> Optional[Dict]:
        """Get the current status of a job"""
        if job_id in self.job_statuses:
            job_info = self.job_statuses[job_id]
            return {
                "job_id": job_id,
                "status": job_info["current_status"],
                "created_at": job_info["created_at"].isoformat(),
                "updated_at": job_info["updated_at"].isoformat(),
                "status_history": job_info["status_history"]
            }
        return None
    
    def get_status_message(self, job_id: str) -> str:
        """Get a human-readable status message for a job"""
        status_info = self.get_status(job_id)
        if not status_info:
            return "Job not found"
        
        current_status = status_info["status"]
        
        # Map status to user-friendly message
        status_messages = {
            "uploaded": "Document uploaded successfully",
            "in_review": "Document is being reviewed",
            "processing": "Processing your document...",
            "ready": "Your results are ready!",
            "needs_attention": "Additional information needed",
            "failed": "Processing failed. Please try again."
        }
        
        return status_messages.get(current_status, f"Status: {current_status}")

# Global instances
notification_manager = NotificationManager()
status_tracker = StatusTracker()