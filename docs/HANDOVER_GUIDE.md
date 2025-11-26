# AI Customer Service Agent - Developer Handover Guide

## Overview

This document provides everything you need to deploy, maintain, and extend the AI Customer Service Agent system.

## System Architecture

### Components

1. **FastAPI Backend** (`src/main.py`)
   - REST API for chat, email, phone integrations
   - WebSocket support for real-time chat
   - Prometheus metrics endpoint

2. **LangChain Agent** (`src/agents/`)
   - `customer_service_agent.py`: Main conversation handler
   - `confidence_scorer.py`: Response confidence calculation
   - `handoff_manager.py`: Human agent handoff logic

3. **RAG System** (`src/knowledge/`)
   - `azure_search.py`: Azure AI Search client
   - `embeddings.py`: Azure OpenAI embeddings
   - `retriever.py`: Document retrieval pipeline

4. **Integrations** (`src/integrations/`)
   - Email (SMTP/IMAP)
   - VoIP (Twilio)
   - Chat widget (WebSocket)

## Setup Instructions

### 1. Azure Resources

Create the following Azure resources:

```bash
# Resource Group
az group create --name ai-cs-rg --location eastus

# Azure OpenAI
az cognitiveservices account create \
  --name ai-cs-openai \
  --resource-group ai-cs-rg \
  --kind OpenAI \
  --sku S0 \
  --location eastus

# Deploy models
az cognitiveservices account deployment create \
  --name ai-cs-openai \
  --resource-group ai-cs-rg \
  --deployment-name gpt-4 \
  --model-name gpt-4 \
  --model-version "0613" \
  --model-format OpenAI \
  --sku-capacity 10 \
  --sku-name "Standard"

# Azure AI Search
az search service create \
  --name ai-cs-search \
  --resource-group ai-cs-rg \
  --sku standard \
  --location eastus
```

### 2. Local Development

```bash
# Clone repository
git clone <your-repo>
cd ai-customer-service-agent

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env

# Edit .env with your Azure credentials
notepad .env
```

### 3. Initialize Knowledge Base

```bash
# Create search index
python scripts/ingest_knowledge_base.py --create-index --source ./data/faqs

# Ingest your documents
python scripts/ingest_knowledge_base.py --source ./path/to/docs --category FAQ
```

### 4. Run the Application

```bash
# Start FastAPI server
uvicorn src.main:app --reload --port 8000

# Test the API
curl http://localhost:8000/health
```

## Configuration Guide

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | Yes |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | Yes |
| `AZURE_OPENAI_DEPLOYMENT_NAME` | GPT-4 deployment name | Yes |
| `AZURE_SEARCH_ENDPOINT` | Azure AI Search endpoint | Yes |
| `AZURE_SEARCH_API_KEY` | Azure AI Search API key | Yes |
| `CONFIDENCE_THRESHOLD` | Min confidence before handoff (0-1) | No (default: 0.7) |
| `HANDOFF_WEBHOOK_URL` | Webhook for handoff notifications | No |

### Confidence Threshold Tuning

The `CONFIDENCE_THRESHOLD` determines when conversations are handed off:

- **0.8-1.0**: Very conservative, fewer handoffs
- **0.7** (recommended): Balanced approach
- **0.5-0.6**: More handoffs for safety
- **<0.5**: Aggressive handoffs

Monitor your handoff rate and adjust accordingly.

## API Documentation

### Chat Endpoint

```http
POST /api/chat/message
Content-Type: application/json

{
  "message": "What are your business hours?",
  "conversation_id": "optional-existing-id",
  "user_id": "user123",
  "channel": "chat"
}
```

Response:
```json
{
  "conversation_id": "abc-123",
  "message": "Our business hours are...",
  "confidence": 0.85,
  "requires_handoff": false,
  "sources": [
    {
      "title": "Business Hours FAQ",
      "source": "faq.txt",
      "score": 0.92
    }
  ]
}
```

### WebSocket Chat

```javascript
const ws = new WebSocket('ws://localhost:8000/api/chat/ws/conversation-123');

ws.send(JSON.stringify({
  message: "Hello",
  user_id: "user123"
}));

ws.onmessage = (event) => {
  const response = JSON.parse(event.data);
  console.log(response.message);
};
```

## Monitoring & Analytics

### Metrics Endpoint

```http
GET /api/monitoring/metrics
```

Returns system-wide metrics:
- Total/active conversations
- Average confidence score
- Average response time
- Handoff rate
- Conversations per hour

### Dashboard Data

```http
GET /api/monitoring/dashboard-data?period_hours=24
```

### Edge Cases for Retraining

```http
GET /api/monitoring/edge-cases?max_confidence=0.5&limit=50
```

Returns low-confidence conversations for analysis.

## Deployment

### Docker

```dockerfile
# Dockerfile included in project
docker build -t ai-cs-agent .
docker run -p 8000:8000 --env-file .env ai-cs-agent
```

### Azure Container Apps

```bash
# Create container app environment
az containerapp env create \
  --name ai-cs-env \
  --resource-group ai-cs-rg \
  --location eastus

# Deploy application
az containerapp create \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --environment ai-cs-env \
  --image <your-registry>/ai-cs-agent:latest \
  --target-port 8000 \
  --ingress external \
  --env-vars from .env
```

## Maintenance

### Updating Knowledge Base

```bash
# Add new documents
python scripts/ingest_knowledge_base.py --source ./new_docs

# Update existing document
# Delete old, upload new with same ID
```

### Monitoring Logs

```bash
# View application logs
az containerapp logs show \
  --name ai-cs-agent \
  --resource-group ai-cs-rg \
  --follow
```

### Performance Tuning

1. **Latency**: Adjust `top_k` in retrieval (fewer docs = faster)
2. **Accuracy**: Increase `top_k`, adjust `min_score` threshold
3. **Cost**: Use GPT-3.5 for simple queries, GPT-4 for complex

## Extending the System

### Adding New Channels

1. Create integration in `src/integrations/`
2. Add API endpoint in `src/api/`
3. Update `ChannelType` enum in `src/models/schemas.py`

### Custom Confidence Scoring

Edit `src/agents/confidence_scorer.py`:
- Add new factors to `calculate_confidence()`
- Adjust weights for existing factors

### Fine-Tuning Prompts

Edit `system_prompt` in `src/agents/customer_service_agent.py`

## Troubleshooting

### Issue: Low confidence scores

**Solution**: 
- Check knowledge base coverage
- Verify embeddings quality
- Review retrieved documents in logs

### Issue: Slow responses

**Solution**:
- Check Azure OpenAI quota
- Reduce `top_k` in retrieval
- Enable response caching

### Issue: High handoff rate

**Solution**:
- Lower `CONFIDENCE_THRESHOLD`
- Improve knowledge base content
- Analyze edge cases and add FAQs

## Support Contacts

- **Azure Issues**: Azure Support Portal
- **Application Bugs**: GitHub Issues
- **Deployment Help**: DevOps Team

## License

MIT License - See LICENSE file
