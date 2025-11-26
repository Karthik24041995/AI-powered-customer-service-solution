"""Application configuration management."""
import os
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Azure OpenAI
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_deployment_name: str = "gpt-4"
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_embedding_deployment: str = "text-embedding-ada-002"

    # Azure AI Search
    azure_search_endpoint: str
    azure_search_api_key: str
    azure_search_index_name: str = "customer-service-kb"

    # Agent Configuration
    confidence_threshold: float = 0.7
    max_conversation_turns: int = 10
    response_timeout_seconds: int = 30
    enable_conversation_memory: bool = True

    # Handoff Configuration
    handoff_webhook_url: str = ""
    handoff_enabled: bool = True
    handoff_confidence_threshold: float = 0.5

    # Email Integration
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    imap_host: str = ""
    imap_port: int = 993
    email_check_interval_seconds: int = 60

    # Live Chat
    chat_widget_enabled: bool = True
    websocket_port: int = 8001
    max_concurrent_chats: int = 100

    # VoIP (Twilio)
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    voip_webhook_url: str = ""

    # Database
    database_url: str = "sqlite:///./ai_cs_agent.db"
    redis_url: str = "redis://localhost:6379/0"

    # Security
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    allowed_origins: Union[List[str], str] = ["http://localhost:3000"]

    @field_validator('allowed_origins', mode='before')
    @classmethod
    def parse_allowed_origins(cls, v):
        """Parse allowed_origins from string or list."""
        if isinstance(v, str):
            # Handle comma-separated string
            return [origin.strip() for origin in v.split(',')]
        return v

    # Monitoring
    enable_metrics: bool = True
    prometheus_port: int = 9090
    log_level: str = "INFO"
    sentry_dsn: str = ""

    # Feature Flags
    enable_edge_case_detection: bool = True
    enable_auto_retraining: bool = False
    enable_sentiment_analysis: bool = True

    # Performance
    max_workers: int = 4
    batch_size: int = 10
    cache_ttl_seconds: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
