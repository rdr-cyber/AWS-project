# AI Bureaucracy Simplifier

A responsible AI system to help people understand government processes and documents using controlled, ethical AI.

## 🏗️ Architecture

**Frontend**: Plain HTML5, CSS3, JavaScript  
**Backend**: AWS Lambda (Python)  
**Queue**: AWS SQS  
**Workers**: Async Lambda processors  
**Storage**: S3 (temp), In-memory tracking  
**AI**: AWS Bedrock (Anthropic Claude) + RAG (FAISS)  
**Monitoring**: CloudWatch  
**Dashboard**: Judge dashboard (/dashboard/judge)

## 🛡️ Data Responsibility Statement

- Uses only synthetic or publicly available data
- No real personal or government documents
- Files auto-deleted after processing
- AI provides guidance, not decisions
- No storage of personal identifiers

## ✅ Features

- Document upload (sample only)
- Step-by-step guidance generation
- Missing-field detection
- Local-language explanation
- Status tracking with 6 states (Uploaded, In review, Processing, Ready, Needs attention, Failed)
- Explainability panel with source tracking
- Judge dashboard with real-time metrics
- Privacy-by-design with mandatory consent

## 🚀 Setup

1. Create AWS account with Bedrock access
2. Deploy Lambda function with proper IAM roles
3. Set up API Gateway
4. Configure S3 for frontend hosting
5. Update frontend with API endpoint

## 📊 Judge Dashboard

Available at `/dashboard/judge` with:
- Real-time system metrics
- Processing success rates
- Explainability panel
- Trend indicators
- Privacy compliance info

## 📁 Project Structure

```
bureaucracy-simplifier/
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── backend/
│   └── lambda_function.py
├── architecture.png
└── README.md
```

## ⚠️ Limitations

- Uses synthetic data only (no real government documents)
- AI provides guidance, not official decisions
- Requires AWS Bedrock access for full functionality
- Not connected to official government systems
- For demonstration purposes only

## 🎯 Problem Solved

Government processes are complex and hard to understand. Existing portals explain "what" but not "how". Our system provides clear, step-by-step guidance using responsible AI that explains processes without giving risky advice.