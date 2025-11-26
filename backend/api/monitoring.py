"""Monitoring and analytics API endpoints."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query

from backend.models.schemas import ConversationMetrics, SystemMetrics
from backend.agents.customer_service_agent import CustomerServiceAgent

logger = logging.getLogger(__name__)
router = APIRouter()

agent = CustomerServiceAgent()


@router.get("/metrics", response_model=SystemMetrics)
async def get_system_metrics():
    """
    Get system-wide performance metrics.
    """
    try:
        metrics = await agent.get_system_metrics()
        return metrics
    
    except Exception as e:
        logger.error(f"Error retrieving metrics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error retrieving metrics: {str(e)}")


@router.get("/conversations", response_model=List[ConversationMetrics])
async def get_conversations(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(100, le=1000)
):
    """
    Get conversation history with optional filtering.
    
    - **start_date**: Filter conversations from this date
    - **end_date**: Filter conversations until this date
    - **status**: Filter by conversation status
    - **limit**: Maximum number of conversations to return
    """
    try:
        conversations = await agent.get_conversations(
            start_date=start_date,
            end_date=end_date,
            status=status,
            limit=limit
        )
        
        return conversations
    
    except Exception as e:
        logger.error(f"Error retrieving conversations: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error retrieving conversations: {str(e)}")


@router.get("/edge-cases")
async def get_edge_cases(
    min_confidence: float = Query(0.0, ge=0.0, le=1.0),
    max_confidence: float = Query(0.5, ge=0.0, le=1.0),
    limit: int = Query(50, le=500)
):
    """
    Get conversations with low confidence scores for retraining.
    
    - **min_confidence**: Minimum confidence threshold
    - **max_confidence**: Maximum confidence threshold
    - **limit**: Maximum number of edge cases to return
    """
    try:
        edge_cases = await agent.get_edge_cases(
            min_confidence=min_confidence,
            max_confidence=max_confidence,
            limit=limit
        )
        
        return {
            "count": len(edge_cases),
            "edge_cases": edge_cases
        }
    
    except Exception as e:
        logger.error(f"Error retrieving edge cases: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error retrieving edge cases: {str(e)}")


@router.post("/feedback")
async def submit_feedback(
    conversation_id: str,
    rating: int = Query(..., ge=1, le=5),
    comment: Optional[str] = None
):
    """
    Submit user feedback for a conversation.
    
    - **conversation_id**: ID of the conversation
    - **rating**: User satisfaction rating (1-5)
    - **comment**: Optional feedback comment
    """
    try:
        await agent.store_feedback(
            conversation_id=conversation_id,
            rating=rating,
            comment=comment
        )
        
        return {
            "status": "success",
            "message": "Feedback recorded"
        }
    
    except Exception as e:
        logger.error(f"Error storing feedback: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error storing feedback: {str(e)}")


@router.get("/dashboard-data")
async def get_dashboard_data(period_hours: int = Query(24, ge=1, le=168)):
    """
    Get aggregated data for monitoring dashboard.
    
    - **period_hours**: Time period in hours (default: 24, max: 168/1 week)
    """
    try:
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=period_hours)
        
        data = await agent.get_dashboard_data(
            start_time=start_time,
            end_time=end_time
        )
        
        return data
    
    except Exception as e:
        logger.error(f"Error retrieving dashboard data: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error retrieving dashboard data: {str(e)}")
