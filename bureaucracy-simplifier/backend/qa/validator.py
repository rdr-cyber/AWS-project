import re
import time
from typing import Dict, List, Tuple, Optional
from enum import Enum
from ..logging.logger import logger, EventType

class ValidationResult(Enum):
    VALID = "valid"
    INVALID_EMPTY = "invalid_empty"
    INVALID_FORMAT = "invalid_format"
    INVALID_SIZE = "invalid_size"
    INVALID_SENSITIVE = "invalid_sensitive"

class QAValidator:
    def __init__(self):
        self.max_text_length = 10000  # Maximum text length allowed
        self.min_text_length = 10     # Minimum text length required
        self.supported_languages = ['en', 'hi', 'ta', 'te', 'kn', 'ml']  # Example languages
        
        # Regex patterns for detecting problematic content
        self.sensitive_patterns = [
            r"\b\d{4}\s?\d{4}\s?\d{4}\b",  # Aadhaar-like pattern
            r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",  # PAN pattern
            r"\b(?:\+91[-\s]?)?[789]\d{9}\b",  # Phone number
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Email
        ]
    
    def validate_input(self, text: str) -> Tuple[ValidationResult, str]:
        """Validate input text for quality and safety"""
        if not text or len(text.strip()) == 0:
            return ValidationResult.INVALID_EMPTY, "Input text is empty"
        
        if len(text) < self.min_text_length:
            return ValidationResult.INVALID_SIZE, f"Input text too short (minimum {self.min_text_length} characters)"
        
        if len(text) > self.max_text_length:
            return ValidationResult.INVALID_SIZE, f"Input text too long (maximum {self.max_text_length} characters)"
        
        # Check for sensitive information
        for pattern in self.sensitive_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return ValidationResult.INVALID_SENSITIVE, "Input contains sensitive information (avoid Aadhaar, PAN, phone, email)"
        
        # Basic format check - ensure it's not just random characters
        words = text.split()
        if len(words) < 3:
            return ValidationResult.INVALID_FORMAT, "Input appears to be too short or not meaningful text"
        
        # Check if text has enough letters vs random characters
        letter_ratio = sum(1 for c in text if c.isalpha() or c.isspace()) / len(text)
        if letter_ratio < 0.5:
            return ValidationResult.INVALID_FORMAT, "Input contains too many non-alphabetic characters"
        
        return ValidationResult.VALID, "Valid input"
    
    def validate_ai_output(self, output: Dict) -> Tuple[bool, List[str]]:
        """Validate AI output before showing to user"""
        issues = []
        
        # Check if output has required fields
        required_fields = ['purpose', 'eligibility', 'required_actions', 'deadlines', 'next_steps']
        for field in required_fields:
            if field not in output or not output[field]:
                issues.append(f"Missing or empty field: {field}")
        
        # Check if required_actions is a list and has content
        if 'required_actions' in output:
            actions = output['required_actions']
            if not isinstance(actions, list) or len(actions) == 0:
                issues.append("Required actions should be a non-empty list")
            else:
                # Check if actions have content
                empty_actions = [i for i, action in enumerate(actions) if not action or len(str(action).strip()) == 0]
                if empty_actions:
                    issues.append(f"Empty actions found at indices: {empty_actions}")
        
        # Check if output has limitations/disclaimers
        has_limitation = ('limitations' in output and output['limitations']) or \
                        ('disclaimer' in output and output['disclaimer'])
        if not has_limitation:
            issues.append("Output missing limitations or disclaimer")
        
        # Check if output has explainability information
        has_explainability = 'explainability' in output
        if not has_explainability:
            issues.append("Output missing explainability information")
        
        return len(issues) == 0, issues

class EdgeCaseHandler:
    def __init__(self):
        self.handled_cases = set()
    
    def handle_empty_upload(self) -> Dict:
        """Handle empty upload case"""
        logger.log(EventType.ERROR, "Empty upload attempted")
        return {
            "error": "No document provided",
            "fallback_message": "Please paste a government document before clicking simplify.",
            "suggestion": "Try copying text from an official government notice or form"
        }
    
    def handle_large_upload(self, size: int, limit: int) -> Dict:
        """Handle large upload case"""
        logger.log(EventType.ERROR, f"Upload too large: {size} > {limit}", 
                  upload_size=size, limit=limit)
        return {
            "error": "Document too large",
            "fallback_message": "Your document exceeds the size limit.",
            "suggestion": "Please reduce the document size or split it into smaller parts."
        }
    
    def handle_corrupt_content(self) -> Dict:
        """Handle corrupt content case"""
        logger.log(EventType.ERROR, "Corrupt or unsupported content detected")
        return {
            "error": "Unsupported content format",
            "fallback_message": "We couldn't process this content.",
            "suggestion": "Please ensure the text is readable and try again."
        }
    
    def handle_ai_timeout(self) -> Dict:
        """Handle AI timeout case"""
        logger.log(EventType.ERROR, "AI processing timed out")
        return {
            "error": "Processing timeout",
            "fallback_message": "We're experiencing high demand. Please try again later.",
            "suggestion": "Try again in a few minutes or contact support if the issue persists."
        }
    
    def handle_ai_failure(self, error_details: str = "") -> Dict:
        """Handle general AI failure case"""
        logger.log(EventType.ERROR, f"AI processing failed: {error_details}")
        return {
            "error": "Processing failed",
            "fallback_message": "We couldn't generate a reliable explanation.",
            "suggestion": "Here's a link to the official government resource for reference."
        }
    
    def handle_sensitive_content(self) -> Dict:
        """Handle sensitive content detection"""
        logger.log(EventType.ERROR, "Sensitive content detected in input")
        return {
            "error": "Sensitive information detected",
            "fallback_message": "Upload failed privacy validation.",
            "suggestion": "Please ensure document doesn't contain sensitive information like Aadhaar, PAN, phone, or email."
        }

class FallbackGenerator:
    def __init__(self):
        pass
    
    def generate_fallback_response(self, error_type: str, original_request: str = "") -> Dict:
        """Generate a safe fallback response when AI fails"""
        fallback_responses = {
            "timeout": {
                "purpose": "Request processing delayed",
                "eligibility": "Unable to determine from current input",
                "required_actions": [
                    "Try again in a few minutes",
                    "Ensure your document text is clear and well-formatted"
                ],
                "deadlines": "Check official sources for accurate deadlines",
                "next_steps": "Retry the request or contact official channels",
                "limitations": "Service temporarily unavailable due to high demand",
                "disclaimer": "This is a fallback response. Always verify with official government sources."
            },
            "corrupt_content": {
                "purpose": "Unable to parse document",
                "eligibility": "Cannot determine eligibility from provided content",
                "required_actions": [
                    "Verify the document is readable",
                    "Ensure the text is copied correctly from the source"
                ],
                "deadlines": "Refer to original document for deadline information",
                "next_steps": "Try with a clearer copy of the document",
                "limitations": "Content could not be processed due to format issues",
                "disclaimer": "This is a fallback response. Always verify with official government sources."
            },
            "sensitive_data": {
                "purpose": "Document validation failed",
                "eligibility": "Cannot process documents containing personal information",
                "required_actions": [
                    "Remove any personal information (Aadhaar, PAN, phone, email)",
                    "Re-upload the document without sensitive data"
                ],
                "deadlines": "Original document deadlines still apply",
                "next_steps": "Contact official channels directly for assistance",
                "limitations": "Processing stopped to protect privacy",
                "disclaimer": "This service does not handle documents with personal information."
            },
            "general_failure": {
                "purpose": "Processing failed",
                "eligibility": "Unable to determine from current input",
                "required_actions": [
                    "Try again with a different document",
                    "Check the document format and clarity"
                ],
                "deadlines": "Refer to original document for deadline information",
                "next_steps": "Visit official government website for assistance",
                "limitations": "AI processing failed to generate response",
                "disclaimer": "This is a fallback response. Always verify with official government sources."
            }
        }
        
        return fallback_responses.get(error_type, fallback_responses["general_failure"])

# Global instances
qa_validator = QAValidator()
edge_case_handler = EdgeCaseHandler()
fallback_generator = FallbackGenerator()