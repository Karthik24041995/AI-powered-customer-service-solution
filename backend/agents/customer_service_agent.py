"""Main customer service agent using LangChain and Azure OpenAI."""
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
from openai import AzureOpenAI

from backend.core.config import settings
from backend.knowledge.retriever import DocumentRetriever
from backend.models.schemas import (
    Message, MessageRole, ChannelType, ConversationStatus,
    ConversationHistory, ConversationMetrics, SystemMetrics
)

logger = logging.getLogger(__name__)


class CustomerServiceAgent:
    """AI agent for customer service conversations."""
    
    def __init__(self):
        """Initialize the customer service agent."""
        self.client = AzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint
        )
        
        self.retriever = DocumentRetriever()
        self.conversations: Dict[str, Dict[str, Any]] = {}
        
        # System prompt for friendly, helpful responses
        self.system_prompt = """You are a friendly and knowledgeable customer service AI assistant. 
Your goal is to help customers with their inquiries using the provided knowledge base context.

Guidelines:
- Be warm, professional, and empathetic
- Answer clearly and concisely
- If you're uncertain, acknowledge it honestly
- Use the context provided to give accurate answers
- Ask clarifying questions when needed
- Avoid being robotic - use natural, conversational language

Context from knowledge base:
{context}"""
        
        logger.info("Customer service agent initialized")
    
    async def process_message(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        channel: ChannelType = ChannelType.CHAT
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a response.
        
        Args:
            message: User's message
            conversation_id: Optional existing conversation ID
            user_id: Optional user identifier
            channel: Communication channel
        
        Returns:
            Dict with response message, sources, and metadata
        """
        try:
            # Create or get conversation
            if not conversation_id:
                conversation_id = str(uuid.uuid4())
                self.conversations[conversation_id] = {
                    "messages": [],
                    "user_id": user_id,
                    "channel": channel,
                    "created_at": datetime.utcnow(),
                    "status": ConversationStatus.ACTIVE
                }
            
            conv = self.conversations[conversation_id]
            
            # Retrieve relevant documents
            search_results = await self.retriever.retrieve(
                query=message,
                top_k=5,
                min_score=0.5
            )
            
            # Format context from retrieved documents
            context = self.retriever.format_context(search_results, max_tokens=2000)
            
            # Build conversation history
            history_messages = []
            for msg in conv["messages"][-10:]:  # Last 10 messages
                history_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # Create messages for Azure OpenAI
            messages = [
                {
                    "role": "system",
                    "content": self.system_prompt.format(context=context)
                }
            ]
            
            # Add conversation history
            messages.extend(history_messages)
            
            # Add current message
            messages.append({
                "role": "user",
                "content": message
            })
            
            # Generate response
            response = self.client.chat.completions.create(
                model=settings.azure_openai_deployment_name,
                messages=messages,
                temperature=0.7,
                max_tokens=500,
                top_p=0.95
            )
            
            assistant_message = response.choices[0].message.content
            
            # Store messages in conversation
            conv["messages"].append({
                "role": "user",
                "content": message,
                "timestamp": datetime.utcnow()
            })
            
            conv["messages"].append({
                "role": "assistant",
                "content": assistant_message,
                "timestamp": datetime.utcnow()
            })
            
            conv["updated_at"] = datetime.utcnow()
            
            # Format sources
            sources = [
                {
                    "title": result.title,
                    "source": result.source,
                    "score": result.score
                }
                for result in search_results[:3]  # Top 3 sources
            ]
            
            return {
                "conversation_id": conversation_id,
                "message": assistant_message,
                "sources": sources if sources else None,
                "suggested_actions": self._generate_suggested_actions(message, assistant_message),
                "metadata": {
                    "retrieved_docs": len(search_results),
                    "context_used": bool(context)
                }
            }
        
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            raise
    
    def _generate_suggested_actions(self, user_message: str, response: str) -> List[str]:
        """Generate suggested follow-up actions."""
        # Simple heuristics - could be enhanced with ML
        suggestions = []
        
        if "?" in user_message:
            suggestions.append("Ask another question")
        
        if len(response) > 200:
            suggestions.append("Request more details")
        
        suggestions.append("Talk to a human agent")
        
        return suggestions[:3]
    
    async def get_conversation_history(self, conversation_id: str) -> Optional[ConversationHistory]:
        """Get full conversation history."""
        conv = self.conversations.get(conversation_id)
        
        if not conv:
            return None
        
        messages = [
            Message(
                role=MessageRole(msg["role"]),
                content=msg["content"],
                timestamp=msg["timestamp"]
            )
            for msg in conv["messages"]
        ]
        
        return ConversationHistory(
            conversation_id=conversation_id,
            user_id=conv["user_id"],
            channel=conv["channel"],
            status=conv["status"],
            messages=messages,
            created_at=conv["created_at"],
            updated_at=conv.get("updated_at", conv["created_at"])
        )
    
    async def close_conversation(self, conversation_id: str, reason: Optional[str] = None):
        """Close a conversation."""
        if conversation_id in self.conversations:
            self.conversations[conversation_id]["status"] = ConversationStatus.RESOLVED
            self.conversations[conversation_id]["closed_reason"] = reason
            logger.info(f"Conversation closed: {conversation_id}")
    
    async def log_email_conversation(self, conversation_id: str, email: str, message: str):
        """Log email conversation."""
        # Placeholder - implement actual database logging
        logger.info(f"Email conversation logged: {conversation_id} - {email}")
    
    async def get_system_metrics(self) -> SystemMetrics:
        """Get system-wide metrics."""
        active_convs = sum(
            1 for conv in self.conversations.values()
            if conv["status"] == ConversationStatus.ACTIVE
        )
        
        return SystemMetrics(
            total_conversations=len(self.conversations),
            active_conversations=active_convs,
            avg_confidence=0.75,  # Placeholder
            avg_response_time_ms=1200,  # Placeholder
            handoff_rate=0.12,  # Placeholder
            conversations_per_hour=25,  # Placeholder
            uptime_seconds=3600  # Placeholder
        )
    
    async def get_conversations(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        status: Optional[str],
        limit: int
    ) -> List[ConversationMetrics]:
        """Get conversations with filtering."""
        # Placeholder - implement actual database query
        return []
    
    async def get_edge_cases(
        self,
        min_confidence: float,
        max_confidence: float,
        limit: int
    ) -> List[Dict[str, Any]]:
        """Get conversations with low confidence for retraining."""
        # Placeholder - implement actual database query
        return []
    
    async def store_feedback(self, conversation_id: str, rating: int, comment: Optional[str]):
        """Store user feedback."""
        # Placeholder - implement actual database storage
        logger.info(f"Feedback stored: {conversation_id} - Rating: {rating}")
    
    async def get_dashboard_data(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Get aggregated dashboard data."""
        # Placeholder - implement actual analytics
        return {
            "total_conversations": len(self.conversations),
            "avg_satisfaction": 4.2,
            "handoff_rate": 0.12,
            "top_categories": ["Billing", "Technical Support", "General Inquiry"]
        }
