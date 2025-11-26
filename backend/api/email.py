"""Email integration API endpoints."""
import logging
from typing import List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, EmailStr

from backend.integrations.email_server import EmailServer
from backend.agents.customer_service_agent import CustomerServiceAgent

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize email server and agent
email_server = EmailServer()
agent = CustomerServiceAgent()


class EmailRequest(BaseModel):
    """Email message request."""
    to: EmailStr
    subject: str
    body: str
    conversation_id: str = None


class EmailResponse(BaseModel):
    """Email response status."""
    status: str
    message_id: str
    conversation_id: str


@router.post("/send", response_model=EmailResponse)
async def send_email(request: EmailRequest, background_tasks: BackgroundTasks):
    """
    Send an email response to a customer.
    """
    try:
        # Send email
        message_id = await email_server.send_email(
            to=request.to,
            subject=request.subject,
            body=request.body
        )
        
        # Log conversation
        conversation_id = request.conversation_id or message_id
        background_tasks.add_task(
            agent.log_email_conversation,
            conversation_id=conversation_id,
            email=request.to,
            message=request.body
        )
        
        return EmailResponse(
            status="sent",
            message_id=message_id,
            conversation_id=conversation_id
        )
    
    except Exception as e:
        logger.error(f"Error sending email: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error sending email: {str(e)}")


@router.post("/check-inbox")
async def check_inbox(background_tasks: BackgroundTasks):
    """
    Manually trigger inbox check for new emails.
    """
    try:
        background_tasks.add_task(email_server.process_inbox)
        return {"status": "checking", "message": "Inbox check started"}
    
    except Exception as e:
        logger.error(f"Error checking inbox: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error checking inbox: {str(e)}")


@router.get("/status")
async def email_status():
    """
    Get email service status.
    """
    try:
        is_connected = await email_server.test_connection()
        
        return {
            "status": "connected" if is_connected else "disconnected",
            "smtp_configured": email_server.is_configured(),
            "last_check": email_server.last_check_time
        }
    
    except Exception as e:
        logger.error(f"Error getting email status: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }
