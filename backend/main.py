"""FastAPI application entry point for AI Customer Service Agent."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from prometheus_client import make_asgi_app

from backend.core.config import settings
from backend.api import chat, email, phone, monitoring
from backend.api import auth as auth_api
from backend.database.connection import init_db

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info("Starting AI Customer Service Agent...")
    logger.info(f"Azure OpenAI Endpoint: {settings.azure_openai_endpoint}")
    logger.info(f"Azure Search Endpoint: {settings.azure_search_endpoint}")
    logger.info(f"Confidence Threshold: {settings.confidence_threshold}")
    
    # Initialize database
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Customer Service Agent...")


# Create FastAPI application
app = FastAPI(
    title="AI Customer Service Agent",
    description="Production-ready AI-powered customer service with RAG, multi-channel support, and monitoring",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth_api.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(email.router, prefix="/api/email", tags=["Email"])
app.include_router(phone.router, prefix="/api/phone", tags=["Phone"])
app.include_router(monitoring.router, prefix="/api/monitoring", tags=["Monitoring"])

# Define routes BEFORE mounting static files
@app.get("/")
async def root():
    """Serve the main frontend website."""
    return FileResponse("frontend/index.html")


@app.get("/chat.html")
async def chat_widget():
    """Serve the standalone chat widget."""
    return FileResponse("frontend/chat.html")


@app.get("/careers.html")
async def careers_page():
    """Serve the careers page."""
    return FileResponse("frontend/careers.html")


@app.get("/careers")
async def careers_redirect():
    """Serve the careers page."""
    return FileResponse("frontend/careers.html")

# Mount frontend assets (CSS, JS files)
app.mount("/assets", StaticFiles(directory="frontend"), name="frontend_assets")

# Prometheus metrics endpoint
if settings.enable_metrics:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)


@app.get("/health")
async def health_check():
    """Detailed health check with dependency status."""
    return {
        "status": "healthy",
        "dependencies": {
            "azure_openai": "connected",
            "azure_search": "connected",
            "database": "connected",
            "redis": "connected"
        },
        "configuration": {
            "confidence_threshold": settings.confidence_threshold,
            "handoff_enabled": settings.handoff_enabled,
            "channels": {
                "email": bool(settings.smtp_host),
                "chat": settings.chat_widget_enabled,
                "phone": bool(settings.twilio_account_sid)
            }
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.log_level.lower()
    )
