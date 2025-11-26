"""Pydantic models for API requests and responses."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator


class MessageRole(str, Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChannelType(str, Enum):
    """Communication channel types."""
    EMAIL = "email"
    CHAT = "chat"
    PHONE = "phone"


class ConversationStatus(str, Enum):
    """Conversation status."""
    ACTIVE = "active"
    WAITING = "waiting"
    HANDED_OFF = "handed_off"
    RESOLVED = "resolved"


class Message(BaseModel):
    """Chat message model."""
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    """Chat request from user."""
    conversation_id: Optional[str] = None
    message: str
    user_id: Optional[str] = None
    channel: ChannelType = ChannelType.CHAT
    metadata: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Chat response to user."""
    conversation_id: str
    message: str
    confidence: float
    requires_handoff: bool
    sources: Optional[List[Dict[str, Any]]] = None
    suggested_actions: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class ConversationHistory(BaseModel):
    """Complete conversation history."""
    conversation_id: str
    user_id: Optional[str]
    channel: ChannelType
    status: ConversationStatus
    messages: List[Message]
    created_at: datetime
    updated_at: datetime
    handoff_reason: Optional[str] = None


class HandoffRequest(BaseModel):
    """Request to hand off conversation to human agent."""
    conversation_id: str
    reason: str
    priority: int = Field(ge=1, le=5, default=3)
    user_info: Optional[Dict[str, Any]] = None
    conversation_summary: str


class KnowledgeDocument(BaseModel):
    """Document for knowledge base ingestion."""
    title: str
    content: str
    source: str
    metadata: Optional[Dict[str, Any]] = None
    doc_id: Optional[str] = None


class SearchResult(BaseModel):
    """Search result from knowledge base."""
    doc_id: str
    title: str
    content: str
    score: float
    source: str
    metadata: Optional[Dict[str, Any]] = None


class ConversationMetrics(BaseModel):
    """Metrics for a conversation."""
    conversation_id: str
    total_turns: int
    avg_confidence: float
    avg_response_time_ms: float
    handed_off: bool
    resolution_status: str
    user_satisfaction: Optional[int] = None


class SystemMetrics(BaseModel):
    """System-wide performance metrics."""
    total_conversations: int
    active_conversations: int
    avg_confidence: float
    avg_response_time_ms: float
    handoff_rate: float
    conversations_per_hour: float
    uptime_seconds: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
