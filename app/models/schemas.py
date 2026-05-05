"""Pydantic models for request/response validation"""

from pydantic import BaseModel
from typing import Optional, List


class WhatsAppIncoming(BaseModel):
    """Incoming WhatsApp message from Twilio webhook"""
    
    From: str
    To: str
    Body: str
    MessageSid: str
    NumMedia: Optional[str] = "0"


class ChatTurn(BaseModel):
    """Single conversation turn for memory"""
    
    user: str
    assistant: str
    topic: str = "general"
    timestamp: str = ""


class UserProfile(BaseModel):
    """User profile for Neo4j storage"""
    
    phone: str
    message_count: int = 0
    created_at: str = ""
    last_seen: str = ""


class RAGContext(BaseModel):
    """RAG pipeline context and results"""
    
    query: str
    chunks: List[str] = []
    sources: List[str] = []
    scores: List[float] = []
    has_context: bool = False


class BotResponse(BaseModel):
    """Final bot response to send to user"""
    
    reply: str
    topic: str
    used_rag: bool
    source_docs: List[str] = []
