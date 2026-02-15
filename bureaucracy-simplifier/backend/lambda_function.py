import json
import boto3
from enum import Enum
from knowledge.rag import RAGSystem
from knowledge.base import KnowledgeBase
from knowledge.loader import initialize_knowledge_base
from logging.logger import logger, EventType
from logging.monitor import monitor, MetricType
from ai_ethics.controller import cost_controller, ethics_guardian
from notifications.notifier import notification_manager, status_tracker, Status, NotificationType
from observability.metrics import metrics_collector, MetricType as MetricsType
from observability.dashboard import dashboard_api
from privacy.manager import privacy_guard
from qa.validator import qa_validator, edge_case_handler, fallback_generator, ValidationResult
import time
import uuid

class JobStatus(Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

# Initialize the knowledge base and RAG system with sample documents
knowledge_base = initialize_knowledge_base()
rag_system = RAGSystem(knowledge_base)

def lambda_handler(event, context):
    # Log the incoming API request
    start_time = time.time()
    http_method = event.get('httpMethod', '').upper()
    path = event.get('path', '/')
    
    logger.log_api_request(
        method=http_method,
        path=path,
        ip_address=event.get('requestContext', {}).get('identity', {}).get('sourceIp'),
        user_id=event.get('requestContext', {}).get('authorizer', {}).get('principalId')
    )
    
    # Handle dashboard route specifically
    if path == '/dashboard/judge':
        return get_judge_dashboard(event, context)
    
    try:
        result = None
        if http_method == 'POST':
            result = create_job(event, context)
        elif http_method == 'GET':
            job_id = event.get('pathParameters', {}).get('jobId', '')
            if job_id:
                result = get_job_status(event, context)
            else:
                result = {
                    "statusCode": 400,
                    "headers": {
                        "Access-Control-Allow-Origin": "*",
                        "Content-Type": "application/json"
                    },
                    "body": json.dumps({"error": "Job ID required for status check"})
                }
        else:
            result = {
                "statusCode": 405,
                "headers": {
                    "Access-Control-Allow-Origin": "*",
                    "Content-Type": "application/json"
                },
                "body": json.dumps({"error": "Method not allowed"})
            }
        
        # Calculate and log API response time
        latency_ms = int((time.time() - start_time) * 1000)
        logger.log(
            EventType.API_REQUEST,
            f"API response completed in {latency_ms}ms",
            method=http_method,
            path=path,
            latency_ms=latency_ms,
            status_code=result["statusCode"]
        )
        
        # Record API response time metric
        monitor.record_metric(MetricType.API_RESPONSE_TIME, latency_ms)
        
        # Update metrics
        metrics_collector.record_metric(
            MetricsType.REQUESTS_SERVED,
            1
        )
        
        return result
    except Exception as e:
        # Log the error
        logger.log_error(
            error_type="lambda_handler_error",
            error_message=str(e),
            traceback=None,
            context={"method": http_method, "path": path}
        )
        
        # Calculate and log error response time
        latency_ms = int((time.time() - start_time) * 1000)
        
        return {
            "statusCode": 500,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps({"error": str(e)})
        }

def create_job(event, context):
    """Create a new processing job"""
    # Generate a unique job ID
    job_id = str(uuid.uuid4())
    
    try:
        # Log job creation
        logger.log_job_event(
            job_id=job_id,
            event_type=EventType.JOB_CREATED,
            status="CREATED"
        )
        
        # Update status to uploaded
        status_tracker.update_status(job_id, Status.UPLOADED, "Document uploaded successfully")
        
        body = json.loads(event.get("body", "{}"))
        document = body.get("text", "")
        location_hint = body.get("location", None)  # Optional location hint
        has_consent = body.get("consent", False)  # User consent for data processing
        
        if not document:
            # Handle empty upload
            error_response = edge_case_handler.handle_empty_upload()
            status_tracker.update_status(job_id, Status.FAILED, "Empty upload")
            return create_error_response(error_response, job_id)
        
        # Validate input using QA checks
        validation_result, validation_message = qa_validator.validate_input(document)
        if validation_result != ValidationResult.VALID:
            error_response = create_edge_case_response(validation_result)
            status_tracker.update_status(job_id, Status.FAILED, validation_message)
            return create_error_response(error_response, job_id)
        
        # Privacy check: validate consent and content
        is_valid_upload = privacy_guard.process_upload(
            file_id=job_id,
            content=document,
            user_id="anonymous",
            has_consent=has_consent
        )
        
        if not is_valid_upload:
            error_response = edge_case_handler.handle_sensitive_content()
            status_tracker.update_status(job_id, Status.FAILED, "Privacy validation failed")
            return create_error_response(error_response, job_id)
        
        # Check cost limits before processing
        if not cost_controller.check_cost_limits(len(document)):
            error_response = edge_case_handler.handle_large_upload(len(document), cost_controller.max_tokens_per_request * 4)
            status_tracker.update_status(job_id, Status.FAILED, "Document too large")
            return create_error_response(error_response, job_id)
        
        # Update status to processing
        status_tracker.update_status(job_id, Status.PROCESSING, "Processing your document...")
        
        # Process document using RAG system
        start_time = time.time()
        try:
            result = rag_system.query(document, location_hint)
            
            # Validate AI output before returning
            is_valid_output, validation_issues = qa_validator.validate_ai_output(result)
            if not is_valid_output:
                logger.log(
                    EventType.ERROR,
                    f"AI output validation failed: {', '.join(validation_issues)}",
                    job_id=job_id,
                    validation_issues=validation_issues
                )
                
                # Generate fallback response
                result = fallback_generator.generate_fallback_response("general_failure", document)
        
        except Exception as ai_error:
            logger.log_error(
                error_type="ai_processing_error",
                error_message=str(ai_error),
                context={"job_id": job_id}
            )
            
            # Generate fallback response for AI failure
            result = fallback_generator.generate_fallback_response("general_failure", document)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        # Record processing time metric
        monitor.record_metric(
            MetricType.AVG_PROCESSING_TIME, 
            processing_time, 
            status="SUCCESS",
            job_id=job_id
        )
        
        # Update metrics
        metrics_collector.record_metric(
            MetricsType.DOCUMENTS_PROCESSED,
            1
        )
        metrics_collector.record_metric(
            MetricsType.AVG_PROCESSING_TIME,
            processing_time
        )
        metrics_collector.record_metric(
            MetricsType.JOBS_SUCCESS_RATE,
            1.0
        )
        
        # Count issues and steps generated
        issues_count = len(result.get("required_actions", []))
        steps_count = len(result.get("required_actions", []))
        
        metrics_collector.record_metric(
            MetricsType.ISSUES_DETECTED,
            issues_count
        )
        metrics_collector.record_metric(
            MetricsType.STEPS_GENERATED,
            steps_count
        )
        
        # Update status to ready
        status_tracker.update_status(job_id, Status.READY, "Your results are ready!")
        
        # Create completion notification
        notification_manager.create_notification(
            user_id="anonymous",
            notification_type=NotificationType.JOB_COMPLETED,
            message="Your document simplification is complete!",
            job_id=job_id
        )
        
        # Log job completion
        logger.log_job_event(
            job_id=job_id,
            event_type=EventType.JOB_COMPLETED,
            status="COMPLETED",
            processing_time_ms=processing_time
        )
        
        # Add job ID to the result for tracking
        result["job_id"] = job_id
        
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps(result)
        }
    except Exception as e:
        # Update status to failed
        status_tracker.update_status(job_id, Status.FAILED, f"Processing failed: {str(e)}")
        
        # Update success rate metric to reflect failure
        metrics_collector.record_metric(
            MetricsType.JOBS_SUCCESS_RATE,
            0.0
        )
        
        # Create failure notification
        notification_manager.create_notification(
            user_id="anonymous",
            notification_type=NotificationType.FAILURE,
            message=f"We couldn't process your document. Error: {str(e)}",
            job_id=job_id
        )
        
        # Record failure metric
        monitor.record_metric(
            MetricType.AVG_PROCESSING_TIME, 
            0,  # Failed jobs don't contribute to processing time
            status="FAILED",
            job_id=job_id
        )
        
        # Log job failure
        logger.log_error(
            error_type="job_processing_failed",
            error_message=str(e),
            context={"job_type": "document_simplification", "job_id": job_id}
        )
        
        logger.log_job_event(
            job_id=job_id,
            event_type=EventType.JOB_FAILED,
            status="FAILED",
            error=str(e)
        )
        
        return {
            "statusCode": 500,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps({"error": str(e)})
        }

def get_job_status(event, context):
    """Get the status of a processing job"""
    job_id = event.get('pathParameters', {}).get('jobId', '')
    
    # Log the job status check
    logger.log(
        EventType.USER_ACTION,
        f"User checked status for job {job_id}",
        job_id=job_id,
        action="check_job_status"
    )
    
    # Get status from tracker
    status_info = status_tracker.get_status(job_id)
    
    if status_info is None:
        return {
            "statusCode": 404,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "error": "Job not found",
                "jobId": job_id
            })
        }
    
    return {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Content-Type": "application/json"
        },
        "body": json.dumps(status_info)
    }

def get_judge_dashboard(event, context):
    """Get the judge dashboard data"""
    try:
        dashboard_data = dashboard_api.get_dashboard_data()
        
        # Add privacy compliance information
        privacy_info = privacy_guard.get_compliance_positioning()
        retention_info = privacy_guard.lifecycle_manager.get_retention_policy_info()
        
        dashboard_data["privacy_compliance"] = privacy_info
        dashboard_data["retention_policy"] = retention_info
        
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps(dashboard_data)
        }
    except Exception as e:
        logger.log_error(
            error_type="dashboard_error",
            error_message=str(e),
            traceback=None,
            context={"path": "/dashboard/judge"}
        )
        
        return {
            "statusCode": 500,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps({"error": str(e)})
        }

def get_notifications(event, context):
    """Get notifications for a user (would require user authentication in real implementation)"""
    # For demo purposes, returning all notifications
    recent_notifications = notification_manager.get_recent_notifications("anonymous", limit=10)
    
    notifications_data = []
    for notif in recent_notifications:
        notifications_data.append({
            "id": notif.id,
            "type": notif.type.value,
            "message": notif.message,
            "timestamp": notif.timestamp.isoformat(),
            "job_id": notif.job_id,
            "read": notif.read
        })
    
    return {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Content-Type": "application/json"
        },
        "body": json.dumps({"notifications": notifications_data})
    }

def create_error_response(error_response, job_id):
    """Create a standardized error response"""
    return {
        "statusCode": 400,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Content-Type": "application/json"
        },
        "body": json.dumps({
            "error": error_response["error"],
            "message": error_response["fallback_message"],
            "suggestion": error_response["suggestion"],
            "job_id": job_id
        })
    }

def create_edge_case_response(validation_result):
    """Create response for various edge case validations"""
    if validation_result == ValidationResult.INVALID_EMPTY:
        return edge_case_handler.handle_empty_upload()
    elif validation_result == ValidationResult.INVALID_SIZE:
        return edge_case_handler.handle_large_upload(0, 0)  # Size and limit would be passed separately
    elif validation_result == ValidationResult.INVALID_SENSITIVE:
        return edge_case_handler.handle_sensitive_content()
    elif validation_result == ValidationResult.INVALID_FORMAT:
        return edge_case_handler.handle_corrupt_content()
    else:
        return edge_case_handler.handle_corrupt_content()