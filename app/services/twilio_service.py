"""Twilio WhatsApp messaging service with validation"""

from twilio.rest import Client
from twilio.request_validator import RequestValidator
from app.config import settings
from typing import List
import logging

logger = logging.getLogger(__name__)


class TwilioService:
    """Twilio WhatsApp service with message validation and sending"""

    def __init__(self):
        """Initialize Twilio client and validator"""
        try:
            self.client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN
            )
            self.validator = RequestValidator(settings.TWILIO_AUTH_TOKEN)
            self.whatsapp_from = settings.TWILIO_WHATSAPP_FROM
            logger.info(f"✅ Twilio initialized: {self.whatsapp_from}")
        except Exception as e:
            logger.error(f"❌ Twilio init failed: {e}")
            raise

    def validate_request(
        self,
        request_url: str,
        post_data: dict,
        signature: str
    ) -> bool:
        """Validate incoming Twilio webhook signature"""
        try:
            is_valid = self.validator.validate(request_url, post_data, signature)
            if is_valid:
                logger.debug("✅ Valid Twilio signature")
            else:
                logger.warning("❌ Invalid Twilio signature")
            return is_valid
        except Exception as e:
            logger.error(f"❌ Signature validation error: {e}")
            return False

    def _split_message(self, text: str, max_length: int = 4096) -> List[str]:
        """Split message into chunks for WhatsApp's character limit"""
        if len(text) <= max_length:
            return [text]

        chunks = []
        current_chunk = ""
        for line in text.split("\n"):
            if len(current_chunk) + len(line) + 1 > max_length:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = line
            else:
                if current_chunk:
                    current_chunk += "\n"
                current_chunk += line

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def send_message(self, to: str, body: str) -> bool:
        """Send WhatsApp message with auto-splitting"""
        try:
            chunks = self._split_message(body)
            for i, chunk in enumerate(chunks):
                msg = self.client.messages.create(
                    from_=self.whatsapp_from,
                    body=chunk,
                    to=to
                )
                logger.info(
                    f"📤 Sent message {msg.sid} ({i+1}/{len(chunks)}) to {to}"
                )
            return True
        except Exception as e:
            logger.error(f"❌ Send failed to {to}: {e}")
            return False


# Singleton instance
twilio_service = TwilioService()
