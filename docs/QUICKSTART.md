# Quick Start Guide

## 1. Install Dependencies

```bash
cd ai-customer-service-agent
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

## 2. Configure Environment

Copy `.env.example` to `.env` and fill in your Azure credentials:

```bash
copy .env.example .env
```

Edit `.env`:
- Set `AZURE_OPENAI_ENDPOINT` to your Azure OpenAI endpoint
- Set `AZURE_OPENAI_API_KEY` to your API key
- Set `AZURE_SEARCH_ENDPOINT` and `AZURE_SEARCH_API_KEY`

## 3. Initialize Knowledge Base

```bash
# Create the search index
python scripts/ingest_knowledge_base.py --create-index --source ./data

# Add your FAQ documents
python scripts/ingest_knowledge_base.py --source ./your-docs --category FAQ
```

## 4. Run the Application

```bash
uvicorn src.main:app --reload --port 8000
```

Visit http://localhost:8000/docs for API documentation.

## 5. Test the API

```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, I need help with billing"}'
```

## 6. Run the Dashboard (Optional)

```bash
cd dashboard
npm install
npm run dev
```

Visit http://localhost:3000

## Next Steps

- See `HANDOVER_GUIDE.md` for detailed deployment instructions
- Check `README.md` for architecture overview
- Review tests in `tests/` directory

## Support

For issues, check the logs:
```bash
# View application logs
tail -f logs/app.log
```

Common issues:
- **Import errors**: Make sure venv is activated
- **Azure connection errors**: Verify credentials in `.env`
- **Search index errors**: Run `--create-index` first
