"""Manager for handling conversation handoffs to human agents."""
import logging
from typing import Dict, Any, Optional
import httpx

from backend.core.config import settings
from backend.models.schemas import HandoffRequest

logger = logging.getLogger(__name__)


class HandoffManager:
    """Manage handoffs from AI to human agents."""
    
    def __init__(self):
        """Initialize handoff manager."""
        self.webhook_url = settings.handoff_webhook_url
        self.enabled = settings.handoff_enabled
        self.confidence_threshold = settings.handoff_confidence_threshold
        self.pending_handoffs: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"Handoff manager initialized (enabled={self.enabled})")
    
    def is_enabled(self) -> bool:
        """Check if handoff is enabled."""
        return self.enabled and bool(self.webhook_url)
    
    async def prepare_handoff(
        self,
        conversation_id: str,
        confidence: float,
        last_message: str
    ):
        """
        Prepare a conversation for handoff.
        
        Args:
            conversation_id: Conversation identifier
            confidence: Current confidence score
            last_message: Last user message
        """
        try:
            self.pending_handoffs[conversation_id] = {
                "confidence": confidence,
                "last_message": last_message,
                "reason": self._generate_handoff_reason(confidence, last_message),
                "priority": self._calculate_priority(confidence)
            }
            
            logger.info(f"Prepared handoff for conversation: {conversation_id}")
        
        except Exception as e:
            logger.error(f"Error preparing handoff: {str(e)}", exc_info=True)
    
    async def execute_handoff(
        self,
        handoff_request: HandoffRequest
    ) -> Dict[str, Any]:
        """
        Execute handoff by notifying helpdesk system.
        
        Args:
            handoff_request: Handoff request details
        
        Returns:
            Response from helpdesk system
        """
        try:
            if not self.is_enabled():
                raise ValueError("Handoff is not enabled or configured")
            
            # Send handoff request to webhook
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json={
                        "conversation_id": handoff_request.conversation_id,
                        "reason": handoff_request.reason,
                        "priority": handoff_request.priority,
                        "user_info": handoff_request.user_info,
                        "summary": handoff_request.conversation_summary
                    },
                    timeout=10.0
                )
                
                response.raise_for_status()
                
                logger.info(f"Handoff executed for: {handoff_request.conversation_id}")
                
                # Remove from pending
                if handoff_request.conversation_id in self.pending_handoffs:
                    del self.pending_handoffs[handoff_request.conversation_id]
                
                return {
                    "status": "success",
                    "message": "Handoff request sent to human agents",
                    "ticket_id": response.json().get("ticket_id")
                }
        
        except httpx.HTTPError as e:
            logger.error(f"HTTP error during handoff: {str(e)}", exc_info=True)
            raise
        except Exception as e:
            logger.error(f"Error executing handoff: {str(e)}", exc_info=True)
            raise
    
    def _generate_handoff_reason(self, confidence: float, last_message: str) -> str:
        """Generate reason for handoff based on confidence and context."""
        if confidence < 0.3:
            return "Very low confidence - AI unable to provide reliable answer"
        elif confidence < 0.5:
            return "Low confidence - Complex query requiring human expertise"
        else:
            return "Customer request for human agent"
    
    def _calculate_priority(self, confidence: float) -> int:
        """
        Calculate handoff priority (1=highest, 5=lowest).
        
        Args:
            confidence: Confidence score
        
        Returns:
            Priority level
        """
        if confidence < 0.2:
            return 1  # Urgent
        elif confidence < 0.4:
            return 2  # High
        elif confidence < 0.6:
            return 3  # Medium
        else:
            return 4  # Low
    
    def get_pending_handoffs(self) -> Dict[str, Dict[str, Any]]:
        """Get all pending handoffs."""
        return self.pending_handoffs.copy()
    
    def is_pending(self, conversation_id: str) -> bool:
        """Check if a conversation has a pending handoff."""
        return conversation_id in self.pending_handoffs
