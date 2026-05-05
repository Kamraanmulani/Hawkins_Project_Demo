"""Memory utility functions for building conversation context"""

from app.services.neo4j_service import neo4j_service
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


def get_context_for_user(phone: str, max_turns: int = 3) -> List[Dict]:
    """Build conversation history for LLM context injection"""
    try:
        history = neo4j_service.get_recent_history(phone, max_turns=max_turns)
        
        # Convert to LLM message format
        messages = []
        for turn in history:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["bot"]})
        
        return messages
    except Exception as e:
        logger.error(f"❌ get_context_for_user failed: {e}")
        return []


def get_user_summary(phone: str) -> str:
    """Get text summary of user's conversation pattern"""
    try:
        stats = neo4j_service.get_user_stats(phone)
        if not stats:
            return "New user"
        
        return (
            f"User has had {stats['total_conversations']} conversations. "
            f"Last seen: {stats['last_seen']}. "
            f"First message: {stats['created_at']}."
        )
    except Exception as e:
        logger.error(f"❌ get_user_summary failed: {e}")
        return "Unable to retrieve user summary"
