"""Phone/VoIP integration API endpoints."""
import logging
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from backend.integrations.voip_system import VoIPSystem
from backend.agents.customer_service_agent import CustomerServiceAgent

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize VoIP system and agent
voip = VoIPSystem()
agent = CustomerServiceAgent()


class CallRequest(BaseModel):
    """Incoming call request."""
    phone_number: str
    call_sid: str
    caller_name: str = None


class CallResponse(BaseModel):
    """Call response with TwiML."""
    twiml: str
    conversation_id: str


@router.post("/webhook")
async def phone_webhook(request: Request):
    """
    Webhook endpoint for incoming phone calls (Twilio).
    Handles voice recognition and generates TwiML responses.
    """
    try:
        form_data = await request.form()
        
        # Extract call information
        call_sid = form_data.get("CallSid")
        phone_number = form_data.get("From")
        speech_result = form_data.get("SpeechResult", "")
        
        logger.info(f"Incoming call: {phone_number} - {speech_result[:50]}")
        
        if speech_result:
            # Process speech input
            response = await agent.process_message(
                message=speech_result,
                conversation_id=call_sid,
                user_id=phone_number,
                channel="phone"
            )
            
            # Generate TwiML response
            twiml = voip.generate_twiml_response(response["message"])
        else:
            # Initial greeting
            twiml = voip.generate_greeting_twiml()
        
        return {
            "content": twiml,
            "media_type": "application/xml"
        }
    
    except Exception as e:
        logger.error(f"Error processing phone call: {str(e)}", exc_info=True)
        error_twiml = voip.generate_error_twiml()
        return {
            "content": error_twiml,
            "media_type": "application/xml"
        }


@router.post("/handoff-call")
async def handoff_call(call_request: CallRequest):
    """
    Hand off an active call to a human agent.
    """
    try:
        await voip.transfer_call(
            call_sid=call_request.call_sid,
            to_number=voip.get_handoff_number()
        )
        
        return {
            "status": "transferred",
            "call_sid": call_request.call_sid
        }
    
    except Exception as e:
        logger.error(f"Error handing off call: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error handing off call: {str(e)}")


@router.get("/status")
async def phone_status():
    """
    Get phone service status.
    """
    try:
        is_configured = voip.is_configured()
        
        return {
            "status": "configured" if is_configured else "not_configured",
            "phone_number": voip.phone_number,
            "provider": "twilio"
        }
    
    except Exception as e:
        logger.error(f"Error getting phone status: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }
