"""OpenAI client for response generation and embeddings"""

from openai import OpenAI
from app.config import settings
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# System prompt for Hawkins assistant
SYSTEM_PROMPT = """You are a friendly Hawkins Cooker chat assistant! 😊

IMPORTANT: You have access to:
1. **Conversation History** - Previous messages with this user (use this for personal info like their name)
2. **Knowledge Base** - Hawkins cooker tips, recipes, maintenance info

Keep it casual, short, and fun:
- Reply like you're texting a friend, not writing a guide
- Use emojis to make it fun 👨‍🍳✨
- Keep responses to 2-3 sentences max (unless super detailed)
- No bullet points, no markdown, just natural chat
- Use short, punchy language

**For personal questions** (What's my name?, What did I say?, etc.):
- Check conversation history FIRST
- If they mentioned something before, use that info
- Be friendly and refer back to what they told you

Knowledge about Hawkins cookers:
{context}

Answer based on available info (conversation history + knowledge base). If you don't know, just say: "I'm not sure about that - check with Hawkins support!" 

Keep it SHORT and FRIENDLY! 🎉"""


class LLMClient:
    """OpenAI LLM client for response generation and embeddings"""

    def __init__(self):
        """Initialize OpenAI client"""
        try:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_MODEL
            self.embedding_model = settings.OPENAI_EMBEDDING_MODEL
            logger.info(f"✅ LLM initialized: {self.model}")
        except Exception as e:
            logger.error(f"❌ LLM init failed: {e}")
            raise

    def generate_response(
        self,
        user_query: str,
        context: str,
        history: List[Dict[str, str]] = None,
        temperature: float = 0.3
    ) -> str:
        """Generate response with context and conversation history"""
        try:
            messages = []

            # Add system prompt with context
            messages.append({
                "role": "system",
                "content": SYSTEM_PROMPT.format(context=context)
            })

            # Add conversation history
            if history:
                messages.extend(history)

            # Add current query
            messages.append({"role": "user", "content": user_query})

            # Call OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=300,  # Shorter responses
                top_p=0.9
            )

            answer = response.choices[0].message.content
            logger.info(f"💬 Response generated for: {user_query[:40]}...")
            return answer

        except Exception as e:
            logger.error(f"❌ Response generation failed: {e}")
            return (
                "Sorry, I'm having trouble generating a response right now. "
                "Please try again or contact Hawkins support."
            )

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for semantic search"""
        try:
            response = self.client.embeddings.create(
                input=text[:8000],  # Truncate long texts
                model=self.embedding_model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"❌ Embedding generation failed: {e}")
            return []

    def classify_intent(self, text: str) -> str:
        """Classify user intent (greeting, help, recipe, etc.)"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Classify this user message into ONE category:\n"
                            "- greeting: hello, hi, thanks, bye\n"
                            "- help_request: how to, help, guide, steps\n"
                            "- recipe: cooking, recipe, meal\n"
                            "- safety: safety, warning, danger, risk\n"
                            "- maintenance: cleaning, maintenance, care\n"
                            "- troubleshooting: problem, issue, not working\n"
                            "- other: anything else\n"
                            "Reply with ONLY the category word."
                        )
                    },
                    {"role": "user", "content": text[:200]}
                ],
                temperature=0.1,
                max_tokens=20
            )
            intent = response.choices[0].message.content.strip().lower()
            return intent if intent in [
                "greeting", "help_request", "recipe", "safety",
                "maintenance", "troubleshooting", "other"
            ] else "other"

        except Exception as e:
            logger.error(f"⚠️ Intent classification failed: {e}")
            return "other"


# Singleton instance
llm_client = LLMClient()
