import json
import boto3
from enum import Enum
from .queue import JobQueue, JobStatus

class JobProcessor:
    def __init__(self):
        self.bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")
        self.job_queue = JobQueue()
    
    def process_doc_summary_job(self, payload):
        """Process document summary job using Bedrock"""
        document = payload.get("document", "")
        
        if not document:
            return {
                "status": JobStatus.FAILED.value,
                "error": "No document provided"
            }
        
        prompt = f"""
You are a government document simplification assistant.

STRICT RULES:
- Do NOT give legal advice
- Do NOT invent facts
- If information is missing, say "Not specified"
- Output must be structured exactly as requested

Document:
{document}

Return JSON with:
purpose
eligibility
required_actions (array)
deadlines
next_steps
limitations
"""
        
        try:
            response = self.bedrock.invoke_model(
                modelId="anthropic.claude-instant-v1",
                contentType="application/json",
                accept="application/json",
                body=json.dumps({
                    "prompt": prompt,
                    "max_tokens_to_sample": 500,
                    "temperature": 0
                })
            )
            
            result = json.loads(response["body"].read())
            text_output = result["completion"]
            
            try:
                parsed = json.loads(text_output)
            except:
                parsed = {
                    "purpose": "Unable to determine",
                    "eligibility": "Not specified",
                    "required_actions": [],
                    "deadlines": "Not specified",
                    "next_steps": "Review document manually",
                    "limitations": "AI-generated summary may be incomplete"
                }
                
            return {
                "status": JobStatus.COMPLETED.value,
                "result": parsed
            }
        except Exception as e:
            return {
                "status": JobStatus.FAILED.value,
                "error": str(e)
            }
    
    def process_job(self, message):
        """Process a single job from the queue"""
        body = json.loads(message['Body'])
        job_type = body['job_type']
        payload = body['payload']
        
        if job_type == 'DOC_SUMMARY':
            return self.process_doc_summary_job(payload)
        # Add more job types as needed
        else:
            return {
                "status": JobStatus.FAILED.value,
                "error": f"Unknown job type: {job_type}"
            }