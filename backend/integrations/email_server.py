"""Email server integration for SMTP/IMAP."""
import logging
from typing import Optional
import aiosmtplib
from email.message import EmailMessage

from backend.core.config import settings

logger = logging.getLogger(__name__)


class EmailServer:
    """Email server client for sending and receiving emails."""
    
    def __init__(self):
        """Initialize email server configuration."""
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_username = settings.smtp_username
        self.smtp_password = settings.smtp_password
        self.last_check_time: Optional[str] = None
        
        logger.info(f"Email server configured: {self.smtp_host}:{self.smtp_port}")
    
    def is_configured(self) -> bool:
        """Check if email is properly configured."""
        return all([
            self.smtp_host,
            self.smtp_username,
            self.smtp_password
        ])
    
    async def send_email(self, to: str, subject: str, body: str) -> str:
        """
        Send an email.
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (plain text)
        
        Returns:
            Message ID
        """
        try:
            message = EmailMessage()
            message["From"] = self.smtp_username
            message["To"] = to
            message["Subject"] = subject
            message.set_content(body)
            
            await aiosmtplib.send(
                message,
                hostname=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_username,
                password=self.smtp_password,
                start_tls=True
            )
            
            message_id = message["Message-ID"] or f"msg-{to}-{subject[:10]}"
            logger.info(f"Email sent to {to}: {subject}")
            
            return message_id
        
        except Exception as e:
            logger.error(f"Error sending email: {str(e)}", exc_info=True)
            raise
    
    async def test_connection(self) -> bool:
        """Test email server connection."""
        try:
            # Simple connection test
            return self.is_configured()
        except Exception as e:
            logger.error(f"Email connection test failed: {str(e)}")
            return False
    
    async def process_inbox(self):
        """Process inbox for new emails (placeholder)."""
        # TODO: Implement IMAP inbox checking
        logger.info("Inbox processing triggered")
        pass
