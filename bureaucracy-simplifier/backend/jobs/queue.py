import json
import boto3
from enum import Enum

class JobStatus(Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class JobQueue:
    def __init__(self):
        self.sqs = boto3.client('sqs', region_name='us-east-1')
        # In a real implementation, you would store the queue URL in environment variables
        # For now, we'll use a placeholder
        self.queue_url = None  # This would be set via environment variable

    def send_job(self, job_type, payload):
        """Send a job to the queue"""
        try:
            message_body = {
                'job_type': job_type.value,
                'payload': payload
            }
            
            response = self.sqs.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(message_body),
                DelaySeconds=0
            )
            return response['MessageId']
        except Exception as e:
            print(f"Error sending job to queue: {str(e)}")
            raise e

    def receive_job(self):
        """Receive a job from the queue"""
        try:
            response = self.sqs.receive_message(
                QueueUrl=self.queue_url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=20
            )
            return response.get('Messages', [])
        except Exception as e:
            print(f"Error receiving job from queue: {str(e)}")
            return []

    def delete_job(self, receipt_handle):
        """Delete a processed job from the queue"""
        try:
            self.sqs.delete_message(
                QueueUrl=self.queue_url,
                ReceiptHandle=receipt_handle
            )
        except Exception as e:
            print(f"Error deleting job from queue: {str(e)}")