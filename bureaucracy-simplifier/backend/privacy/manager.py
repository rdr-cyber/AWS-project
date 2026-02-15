import time
import re
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple
from ..logging.logger import logger, EventType

class DataClassification(Enum):
    PUBLIC_SAMPLE = "public_sample"
    SYNTHETIC_DOC = "synthetic_doc"
    USER_UPLOADED_DEMO = "user_uploaded_demo"
    UNKNOWN = "unknown"

class DataLifecycleManager:
    def __init__(self):
        # In a real implementation, this would connect to a database
        # For now, we'll use in-memory tracking
        self.tracked_files: Dict[str, Dict] = {}
        self.auto_delete_after_hours = 24  # Auto-delete after 24 hours
    
    def classify_data(self, content: str) -> Tuple[DataClassification, List[str]]:
        """Classify the data and identify any sensitive information"""
        classification = DataClassification.USER_UPLOADED_DEMO  # Default assumption
        sensitive_indicators = []
        
        # Check for sensitive information patterns
        patterns = {
            "aadhaar": r"\b\d{4}\s?\d{4}\s?\d{4}\b|\b\d{12}\b",
            "pan": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
            "phone": r"\b(?:\+91[-\s]?)?[789]\d{9}\b",
            "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            "bank_account": r"\b\d{9,18}\b",  # Basic bank account pattern
            "passport": r"\b[A-Z]{1,2}\d{7,8}\b"
        }
        
        for indicator, pattern in patterns.items():
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                sensitive_indicators.extend(matches)
        
        # If sensitive data detected, classify as unknown (potentially restricted)
        if sensitive_indicators:
            classification = DataClassification.UNKNOWN
        else:
            # If no sensitive data, assume it's a demo/sample document
            classification = DataClassification.USER_UPLOADED_DEMO
        
        return classification, sensitive_indicators
    
    def register_file(self, file_id: str, content: str, user_id: str = "anonymous") -> bool:
        """Register a file for tracking in the lifecycle"""
        classification, sensitive_indicators = self.classify_data(content)
        
        if classification == DataClassification.UNKNOWN and sensitive_indicators:
            logger.log(
                EventType.ERROR,
                "Sensitive data detected in uploaded content",
                file_id=file_id,
                user_id=user_id,
                sensitive_data_found=sensitive_indicators
            )
            return False  # Reject file with sensitive data
        
        self.tracked_files[file_id] = {
            "file_id": file_id,
            "user_id": user_id,
            "classification": classification.value,
            "upload_time": datetime.utcnow(),
            "content_preview": content[:100],  # Only store a preview
            "deleted": False
        }
        
        logger.log(
            EventType.USER_ACTION,
            "File registered in lifecycle management",
            file_id=file_id,
            classification=classification.value,
            user_id=user_id
        )
        
        return True
    
    def should_auto_delete(self, file_id: str) -> bool:
        """Check if a file should be auto-deleted based on retention policy"""
        if file_id not in self.tracked_files:
            return False
        
        file_info = self.tracked_files[file_id]
        if file_info["deleted"]:
            return False  # Already deleted
        
        upload_time = file_info["upload_time"]
        delete_after = upload_time + timedelta(hours=self.auto_delete_after_hours)
        
        return datetime.utcnow() > delete_after
    
    def auto_delete_expired_files(self):
        """Automatically delete files that have exceeded retention period"""
        files_to_delete = []
        
        for file_id, file_info in self.tracked_files.items():
            if self.should_auto_delete(file_id) and not file_info["deleted"]:
                files_to_delete.append(file_id)
        
        for file_id in files_to_delete:
            self.delete_file(file_id)
        
        return len(files_to_delete)
    
    def delete_file(self, file_id: str):
        """Delete a file and update tracking"""
        if file_id not in self.tracked_files:
            return False
        
        # Mark as deleted (in a real system, this would also delete from storage)
        self.tracked_files[file_id]["deleted"] = True
        self.tracked_files[file_id]["deletion_time"] = datetime.utcnow()
        
        logger.log(
            EventType.USER_ACTION,
            "File auto-deleted per retention policy",
            file_id=file_id,
            deletion_reason="retention_policy"
        )
        
        return True
    
    def get_retention_policy_info(self) -> Dict[str, str]:
        """Get information about the retention policy"""
        return {
            "policy_duration_hours": str(self.auto_delete_after_hours),
            "policy_description": "Files are auto-deleted after specified period to ensure privacy",
            "data_minimization_applied": "true",
            "sensitive_data_protection": "true"
        }

class PrivacyGuard:
    def __init__(self):
        self.lifecycle_manager = DataLifecycleManager()
        self.consent_required = True
    
    def validate_consent(self, has_user_consent: bool) -> bool:
        """Validate that user has provided consent for data processing"""
        if self.consent_required and not has_user_consent:
            logger.log(
                EventType.ERROR,
                "Upload blocked: User consent not provided",
                consent_required=self.consent_required
            )
            return False
        return True
    
    def validate_content(self, content: str) -> Tuple[bool, List[str]]:
        """Validate content doesn't contain sensitive information"""
        classification, sensitive_indicators = self.lifecycle_manager.classify_data(content)
        
        if classification == DataClassification.UNKNOWN and sensitive_indicators:
            logger.log(
                EventType.ERROR,
                "Upload blocked: Sensitive data detected",
                sensitive_data_found=sensitive_indicators
            )
            return False, sensitive_indicators
        
        return True, sensitive_indicators
    
    def process_upload(self, file_id: str, content: str, user_id: str = "anonymous", has_consent: bool = False) -> bool:
        """Process an upload with privacy checks"""
        # Validate consent
        if not self.validate_consent(has_consent):
            return False
        
        # Validate content
        is_valid, sensitive_items = self.validate_content(content)
        if not is_valid:
            return False
        
        # Register file in lifecycle
        return self.lifecycle_manager.register_file(file_id, content, user_id)
    
    def get_compliance_positioning(self) -> Dict[str, str]:
        """Get compliance positioning information"""
        return {
            "positioning": "privacy_by_design",
            "data_minimization": "true",
            "public_data_only": "true",
            "no_official_authority": "true",
            "retention_policy_applied": "true"
        }

# Global privacy guard instance
privacy_guard = PrivacyGuard()