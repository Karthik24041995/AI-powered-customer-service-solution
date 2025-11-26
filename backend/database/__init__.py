"""Database module for the AI Customer Service Agent."""
from backend.database.connection import engine, SessionLocal, Base, get_db, init_db
from backend.database.models import User, Subscription, UserSession, ChatHistory

__all__ = [
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "init_db",
    "User",
    "Subscription",
    "UserSession",
    "ChatHistory"
]
