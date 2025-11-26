FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir uvicorn[standard] fastapi pydantic-settings \
    azure-search-documents azure-core openai langchain langchain-openai \
    prometheus-client websockets aiosmtplib email-validator redis \
    sqlalchemy python-jose passlib phonenumbers python-dateutil \
    structlog python-json-logger tenacity

# Copy application code
COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY frontend/ ./frontend/
COPY data/ ./data/

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run application
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
