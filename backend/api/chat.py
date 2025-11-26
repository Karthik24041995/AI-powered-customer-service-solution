"""Chat API endpoints for real-time conversations."""
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from backend.models.schemas import ChatRequest, ChatResponse, ConversationHistory
from backend.agents.customer_service_agent import CustomerServiceAgent
from backend.agents.confidence_scorer import ConfidenceScorer
from backend.agents.handoff_manager import HandoffManager

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize agent components
agent = CustomerServiceAgent()
confidence_scorer = ConfidenceScorer()
handoff_manager = HandoffManager()


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest):
    """
    Send a message and get AI response.
    
    - **conversation_id**: Optional existing conversation ID
    - **message**: User message text
    - **user_id**: Optional user identifier
    - **channel**: Communication channel (chat/email/phone)
    - **metadata**: Additional context information
    """
    try:
        logger.info(f"Processing message: {request.message[:50]}...")
        
        # Get AI response from agent
        response = await agent.process_message(
            message=request.message,
            conversation_id=request.conversation_id,
            user_id=request.user_id,
            channel=request.channel
        )
        
        # Calculate confidence score
        confidence = confidence_scorer.calculate_confidence(
            response=response,
            retrieved_docs=response.get("sources", [])
        )
        
        # Check if handoff is needed
        requires_handoff = confidence < confidence_scorer.threshold
        
        if requires_handoff and handoff_manager.is_enabled():
            logger.warning(f"Low confidence ({confidence:.2f}), preparing handoff")
            handoff_manager.prepare_handoff(
                conversation_id=response["conversation_id"],
                confidence=confidence,
                last_message=request.message
            )
        
        return ChatResponse(
            conversation_id=response["conversation_id"],
            message=response["message"],
            confidence=confidence,
            requires_handoff=requires_handoff,
            sources=response.get("sources"),
            suggested_actions=response.get("suggested_actions"),
            metadata=response.get("metadata")
        )
    
    except Exception as e:
        logger.error(f"Error processing message: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@router.get("/conversation/{conversation_id}", response_model=ConversationHistory)
async def get_conversation(conversation_id: str):
    """
    Retrieve full conversation history by ID.
    """
    try:
        history = await agent.get_conversation_history(conversation_id)
        
        if not history:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return history
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving conversation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error retrieving conversation: {str(e)}")


@router.delete("/conversation/{conversation_id}")
async def close_conversation(conversation_id: str, reason: Optional[str] = None):
    """
    Close an active conversation.
    """
    try:
        await agent.close_conversation(conversation_id, reason)
        return {"status": "success", "message": f"Conversation {conversation_id} closed"}
    
    except Exception as e:
        logger.error(f"Error closing conversation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error closing conversation: {str(e)}")


@router.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    """
    WebSocket endpoint for real-time chat.
    """
    await websocket.accept()
    logger.info(f"WebSocket connection established: {conversation_id}")
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message = data.get("message", "")
            
            if not message:
                continue
            
            # Process message
            response = await agent.process_message(
                message=message,
                conversation_id=conversation_id,
                user_id=data.get("user_id")
            )
            
            # Calculate confidence
            confidence = confidence_scorer.calculate_confidence(
                response=response,
                retrieved_docs=response.get("sources", [])
            )
            
            # Send response back to client
            await websocket.send_json({
                "conversation_id": conversation_id,
                "message": response["message"],
                "confidence": confidence,
                "requires_handoff": confidence < confidence_scorer.threshold,
                "sources": response.get("sources", [])
            })
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket connection closed: {conversation_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        await websocket.close()
