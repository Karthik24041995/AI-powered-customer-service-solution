"""Confidence scoring for AI responses."""
import logging
from typing import Dict, Any, List

from backend.core.config import settings

logger = logging.getLogger(__name__)


class ConfidenceScorer:
    """Calculate confidence scores for agent responses."""
    
    def __init__(self):
        """Initialize confidence scorer."""
        self.threshold = settings.confidence_threshold
        logger.info(f"Confidence scorer initialized with threshold: {self.threshold}")
    
    def calculate_confidence(
        self,
        response: Dict[str, Any],
        retrieved_docs: List[Dict[str, Any]]
    ) -> float:
        """
        Calculate confidence score for a response.
        
        Factors considered:
        - Number of retrieved documents
        - Average relevance score of documents
        - Response length and completeness
        - Presence of uncertainty phrases
        
        Args:
            response: Agent's response dict
            retrieved_docs: List of retrieved knowledge base documents
        
        Returns:
            Confidence score between 0.0 and 1.0
        """
        try:
            scores = []
            
            # 1. Document retrieval score (30%)
            if retrieved_docs:
                avg_doc_score = sum(doc.get("score", 0) for doc in retrieved_docs) / len(retrieved_docs)
                scores.append(avg_doc_score * 0.3)
            else:
                scores.append(0.0)
            
            # 2. Number of sources score (20%)
            num_docs = len(retrieved_docs)
            if num_docs >= 3:
                scores.append(0.2)
            elif num_docs == 2:
                scores.append(0.15)
            elif num_docs == 1:
                scores.append(0.10)
            else:
                scores.append(0.0)
            
            # 3. Response completeness score (30%)
            message = response.get("message", "")
            if len(message) > 100:  # Substantial response
                scores.append(0.3)
            elif len(message) > 50:
                scores.append(0.2)
            else:
                scores.append(0.1)
            
            # 4. Uncertainty detection (20% penalty)
            uncertainty_phrases = [
                "i'm not sure",
                "i don't know",
                "i'm uncertain",
                "i cannot confirm",
                "i don't have information",
                "unclear",
                "maybe",
                "possibly"
            ]
            
            message_lower = message.lower()
            uncertainty_count = sum(
                1 for phrase in uncertainty_phrases 
                if phrase in message_lower
            )
            
            if uncertainty_count == 0:
                scores.append(0.2)
            elif uncertainty_count == 1:
                scores.append(0.1)
            else:
                scores.append(0.0)
            
            # Calculate final confidence
            confidence = sum(scores)
            confidence = max(0.0, min(1.0, confidence))  # Clamp to [0, 1]
            
            logger.info(f"Calculated confidence: {confidence:.2f}")
            return confidence
        
        except Exception as e:
            logger.error(f"Error calculating confidence: {str(e)}", exc_info=True)
            return 0.5  # Default middle value on error
    
    def should_handoff(self, confidence: float) -> bool:
        """
        Determine if conversation should be handed off to human.
        
        Args:
            confidence: Confidence score
        
        Returns:
            True if handoff is recommended
        """
        return confidence < self.threshold
    
    def get_confidence_level(self, confidence: float) -> str:
        """
        Get human-readable confidence level.
        
        Args:
            confidence: Confidence score
        
        Returns:
            Confidence level string
        """
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.6:
            return "medium"
        elif confidence >= 0.4:
            return "low"
        else:
            return "very_low"
