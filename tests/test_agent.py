"""Unit tests for customer service agent."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from backend.agents.customer_service_agent import CustomerServiceAgent
from backend.agents.confidence_scorer import ConfidenceScorer
from backend.models.schemas import ChannelType


@pytest.fixture
def agent():
    """Create agent instance for testing."""
    with patch("src.agents.customer_service_agent.AzureOpenAI"):
        with patch("src.agents.customer_service_agent.DocumentRetriever"):
            return CustomerServiceAgent()


@pytest.fixture
def confidence_scorer():
    """Create confidence scorer for testing."""
    return ConfidenceScorer()


class TestCustomerServiceAgent:
    """Test suite for CustomerServiceAgent."""
    
    @pytest.mark.asyncio
    async def test_process_message_creates_conversation(self, agent):
        """Test that processing a message creates a new conversation."""
        # Mock dependencies
        agent.retriever.retrieve = AsyncMock(return_value=[])
        agent.client.chat.completions.create = Mock(return_value=Mock(
            choices=[Mock(message=Mock(content="Hello! How can I help?"))]
        ))
        
        response = await agent.process_message(
            message="Hi, I need help",
            channel=ChannelType.CHAT
        )
        
        assert "conversation_id" in response
        assert response["message"] == "Hello! How can I help?"
        assert len(agent.conversations) == 1
    
    @pytest.mark.asyncio
    async def test_process_message_uses_context(self, agent):
        """Test that agent uses retrieved context."""
        # Mock retrieval with results
        mock_results = [
            Mock(title="FAQ", content="Answer here", score=0.9, source="faq.txt")
        ]
        agent.retriever.retrieve = AsyncMock(return_value=mock_results)
        agent.retriever.format_context = Mock(return_value="Context text")
        
        agent.client.chat.completions.create = Mock(return_value=Mock(
            choices=[Mock(message=Mock(content="Based on our FAQ..."))]
        ))
        
        response = await agent.process_message(message="What is your policy?")
        
        assert "sources" in response
        assert len(response["sources"]) > 0


class TestConfidenceScorer:
    """Test suite for ConfidenceScorer."""
    
    def test_high_confidence_with_good_docs(self, confidence_scorer):
        """Test confidence scoring with high-quality documents."""
        response = {"message": "Here is a comprehensive answer based on our documentation."}
        retrieved_docs = [
            {"score": 0.9},
            {"score": 0.85},
            {"score": 0.8}
        ]
        
        confidence = confidence_scorer.calculate_confidence(response, retrieved_docs)
        
        assert confidence > 0.7
        assert not confidence_scorer.should_handoff(confidence)
    
    def test_low_confidence_with_uncertainty(self, confidence_scorer):
        """Test confidence scoring detects uncertainty."""
        response = {"message": "I'm not sure about this."}
        retrieved_docs = [{"score": 0.4}]
        
        confidence = confidence_scorer.calculate_confidence(response, retrieved_docs)
        
        assert confidence < 0.5
        assert confidence_scorer.should_handoff(confidence)
    
    def test_confidence_level_categories(self, confidence_scorer):
        """Test confidence level categorization."""
        assert confidence_scorer.get_confidence_level(0.9) == "high"
        assert confidence_scorer.get_confidence_level(0.7) == "medium"
        assert confidence_scorer.get_confidence_level(0.4) == "low"
        assert confidence_scorer.get_confidence_level(0.2) == "very_low"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
