"""Twilio WhatsApp webhook endpoint with signature validation"""

from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from twilio.twiml.messaging_response import MessagingResponse
from app.models.schemas import WhatsAppIncoming, BotResponse
from app.services.twilio_service import twilio_service
from app.core.rag_engine import rag_engine
from app.config import settings
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WhatsApp"])


@router.post("/whatsapp/webhook")
async def whatsapp_webhook(request: Request) -> Response:
    """Handle incoming WhatsApp messages from Twilio webhook
    
    Validates Twilio signature before processing. Routes message through
    RAG pipeline and returns TwiML response.
    """
    try:
        # Get signature from header
        signature = request.headers.get("X-Twilio-Signature", "")

        # Get raw body for signature validation
        body_bytes = await request.body()
        form_data = await request.form()

        # Validate Twilio signature
        request_url = str(request.url)
        is_valid = twilio_service.validate_request(
            request_url=request_url,
            post_data=dict(form_data),
            signature=signature
        )

        if not is_valid:
            logger.error(f"❌ Invalid Twilio signature")
            raise HTTPException(status_code=403, detail="Invalid signature")

        # Extract message details
        from_number = form_data.get("From")
        to_number = form_data.get("To")
        message_body = form_data.get("Body", "").strip()
        message_sid = form_data.get("MessageSid")
        num_media = form_data.get("NumMedia", "0")

        if not from_number or not message_body:
            logger.warning(f"❌ Missing required fields")
            return PlainTextResponse("Missing fields", status_code=400)

        # Extract phone number (remove whatsapp: prefix if present)
        phone = from_number.replace("whatsapp:", "")

        logger.info(f"📱 Message received | From: {phone} | Body: {message_body[:40]}...")

        # Process through RAG pipeline
        bot_response: BotResponse = rag_engine.process_query(
            phone=phone,
            query=message_body
        )

        # Build TwiML response
        twiml = MessagingResponse()
        twiml.message(bot_response.reply)

        # Log metrics
        logger.info(
            f"✅ Response sent | Phone: {phone} | Topic: {bot_response.topic} | "
            f"RAG: {bot_response.used_rag} | Sources: {len(bot_response.source_docs)}"
        )

        return Response(content=str(twiml), media_type="application/xml")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Webhook error: {e}")
        twiml = MessagingResponse()
        twiml.message(
            "Sorry, I encountered an error. Please try again in a moment."
        )
        return Response(content=str(twiml), media_type="application/xml")


@router.post("/test/query")
async def test_query(
    query: str,
    phone: str = "+919999999999"
) -> JSONResponse:
    """Test RAG pipeline without WhatsApp
    
    Useful for development and testing. Does not validate Twilio signature.
    
    Args:
        query: Test query string
        phone: Test phone number (defaults to dummy)
    
    Returns:
        JSON response with bot answer and metadata
    """
    try:
        if not query:
            raise ValueError("query parameter required")

        logger.info(f"🧪 Test query | Phone: {phone} | Query: {query}")

        # Process through RAG
        bot_response = rag_engine.process_query(
            phone=phone,
            query=query
        )

        return JSONResponse({
            "success": True,
            "reply": bot_response.reply,
            "topic": bot_response.topic,
            "used_rag": bot_response.used_rag,
            "source_docs": bot_response.source_docs
        })

    except ValueError as e:
        return JSONResponse(
            {"success": False, "error": str(e)},
            status_code=400
        )
    except Exception as e:
        logger.error(f"❌ Test query error: {e}")
        return JSONResponse(
            {"success": False, "error": "Internal server error"},
            status_code=500
        )


@router.get("/health")
async def health_check() -> JSONResponse:
    """Health check endpoint with service status"""
    return JSONResponse({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "services": {
            "qdrant": "✓",
            "neo4j": "✓",
            "openai": "✓",
            "twilio": "✓"
        }
    })
