# Project Structure

```
AI-customer-service-agentbot-Python/
│
├── backend/                      # Backend Python application
│   ├── __init__.py
│   ├── main.py                  # FastAPI application entry point
│   │
│   ├── core/                    # Core configuration
│   │   ├── __init__.py
│   │   └── config.py           # Settings and configuration
│   │
│   ├── api/                     # API endpoints
│   │   ├── __init__.py
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── chat.py             # Chat endpoints
│   │   ├── email.py            # Email integration endpoints
│   │   ├── phone.py            # Phone/VoIP endpoints
│   │   └── monitoring.py       # Monitoring endpoints
│   │
│   ├── auth/                    # Authentication & authorization
│   │   ├── __init__.py
│   │   ├── service.py          # Auth business logic
│   │   ├── dependencies.py     # FastAPI auth dependencies
│   │   └── schemas.py          # Auth request/response models
│   │
│   ├── database/                # Database layer
│   │   ├── __init__.py
│   │   ├── connection.py       # Database connection & session
│   │   └── models.py           # SQLAlchemy models
│   │
│   ├── agents/                  # AI agents
│   │   ├── __init__.py
│   │   ├── customer_service_agent.py  # Main CS agent
│   │   ├── confidence_scorer.py       # Confidence scoring
│   │   └── handoff_manager.py         # Human handoff logic
│   │
│   ├── knowledge/               # Knowledge base & RAG
│   │   ├── __init__.py
│   │   ├── azure_search.py     # Azure AI Search integration
│   │   ├── embeddings.py       # Embedding generation
│   │   └── retriever.py        # Document retrieval
│   │
│   ├── integrations/            # External integrations
│   │   ├── __init__.py
│   │   ├── email_server.py     # Email integration
│   │   ├── voip_system.py      # VoIP/Twilio integration
│   │   └── chat_widget.py      # Chat widget integration
│   │
│   └── models/                  # Data models & schemas
│       ├── __init__.py
│       └── schemas.py          # Pydantic models
│
├── frontend/                    # Frontend web application
│   ├── index.html              # Main website
│   ├── chat.html               # Standalone chat widget
│   ├── styles.css              # CSS styles
│   ├── main.js                 # Main JavaScript
│   ├── chatbot.js              # Chatbot functionality
│   └── auth.js                 # Authentication UI & logic
│
├── docs/                        # Documentation
│   ├── DEPLOYMENT.md           # Deployment guide
│   ├── HANDOVER_GUIDE.md       # Human handoff guide
│   ├── PROJECT_SUMMARY.md      # Project summary
│   └── QUICKSTART.md           # Quick start guide
│
├── scripts/                     # Deployment & utility scripts
│   ├── deploy_all_resources.ps1 # Unified Azure deployment (recommended)
│   ├── deploy_runbook_v2.ps1    # Auto-deployment runbook
│   └── ingest_knowledge_base.py # Knowledge base ingestion
│
├── data/                        # Data files
│   └── sample_faq.txt          # Sample FAQ data
│
├── tests/                       # Test files
│   └── test_agent.py           # Agent tests
│
├── dashboard/                   # Optional admin dashboard
│   ├── package.json
│   └── src/
│       └── App.tsx
│
├── .env                         # Environment variables (local)
├── .env.example                 # Example environment file
├── .gitignore                   # Git ignore rules
├── Dockerfile                   # Docker container definition
├── requirements.txt             # Python dependencies
├── README.md                    # Project README
└── PROJECT_STRUCTURE.md         # This file

```

## Key Directories

### Backend (`backend/`)
The main Python application built with FastAPI. Contains all server-side logic including:
- REST API endpoints
- Authentication system (JWT-based)
- Database models and connections
- AI agents (LangChain + Azure OpenAI)
- Knowledge base integration (Azure AI Search)
- Multi-channel integrations (email, chat, phone)

### Frontend (`frontend/`)
Web application with vanilla HTML/CSS/JavaScript:
- Responsive website with modern design
- Authentication UI (login/signup/profile)
- Real-time chat interface
- Standalone embeddable chat widget

Files:
- `index.html` - Main website
- `chat.html` - Standalone chat widget page
- `chatbot.js` - Chat functionality and API integration
- `styles.css` - Modern responsive styling
- `main.js` - Main website JavaScript
- `auth.js` - Authentication UI logic

### Database
- **Local**: SQLite (`ai_cs_agent.db`)
- **Production**: PostgreSQL (Azure Database)
- **ORM**: SQLAlchemy
- **Migrations**: Alembic

### Authentication
- **Type**: JWT (JSON Web Tokens)
- **Algorithm**: HS256
- **Password Hashing**: bcrypt
- **Features**: User registration, login, refresh tokens, sessions, password reset

### AI & Knowledge Base
- **LLM**: Azure OpenAI (GPT-4)
- **Embeddings**: text-embedding-ada-002
- **Vector Store**: Azure AI Search
- **Framework**: LangChain

## Running the Application

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker
```bash
# Build image
docker build -t ai-customer-service .

# Run container
docker run -p 8000:8000 --env-file .env ai-customer-service
```

### Azure Deployment
```powershell
# Complete deployment (infrastructure + application)
.\scripts\deploy_all_resources.ps1 -ResourceGroup "ai-cs-rg" -Location "eastus"

# Or build and push only (auto-deployment webhook will update Container App)
az acr build --registry <registry-name> --image ai-customer-service:v1.0.0 .
```

**Auto-Deployment**: ACR webhook triggers Automation runbook on image push, which automatically updates the Container App with the new image.

## Environment Variables

See `.env.example` for required configuration:
- Azure OpenAI credentials
- Azure AI Search credentials
- Database connection strings
- Authentication secrets
- Integration credentials (email, phone, etc.)
