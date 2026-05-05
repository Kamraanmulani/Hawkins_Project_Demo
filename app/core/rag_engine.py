"""RAG Engine - Main orchestrator for semantic search and response generation"""

from app.services.qdrant_service import qdrant_service
from app.services.neo4j_service import neo4j_service
from app.core.llm_client import llm_client
from app.core.memory import get_context_for_user
from app.models.schemas import BotResponse
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
import time

logger = logging.getLogger(__name__)

# Greeting and help keywords
GREETING_KEYWORDS = frozenset([
    "hi", "hello", "hey", "greetings", "good morning", "good afternoon",
    "good evening", "how are you", "what's up", "howdy", "thanks", "thank you"
])

HELP_KEYWORDS = frozenset([
    "help", "how to", "guide", "steps", "instructions", "tutorial",
    "explain", "show me", "teach", "understand", "learn"
])


class RAGEngine:
    """RAG pipeline: Semantic search + LLM response generation"""

    def __init__(self):
        """Initialize RAG engine with services"""
        try:
            self.qdrant = qdrant_service
            self.neo4j = neo4j_service
            self.llm = llm_client
            self.executor = ThreadPoolExecutor(max_workers=3)  # For parallel execution
            logger.info("🚀 RAG Engine initialized")
        except Exception as e:
            logger.error(f"❌ RAG init failed: {e}")
            raise

    def process_query(self, phone: str, query: str) -> BotResponse:
        """Process user query through complete RAG pipeline - Optimized for <3s latency"""
        start_time = time.time()
        
        try:
            # Ensure user exists in Neo4j (fast operation)
            self.neo4j.get_or_create_user(phone)

            # Step 1: Check for greetings/help (instant response - NO API CALLS)
            if self._is_greeting(query):
                return self._greeting_response()

            if self._is_help_request(query):
                return self._help_response()

            # Step 2: ALWAYS get conversation history from Neo4j (user context) ⚡
            try:
                history = get_context_for_user(phone, max_turns=5)  # Get more history for context
            except Exception as e:
                logger.warning(f"⚠️ History retrieval failed: {e}")
                history = []

            # Step 3: Fast Qdrant search in parallel ⚡
            qdrant_future = self.executor.submit(
                self.qdrant.search,
                query=query,
                top_k=2,
                category_filter=None,
                score_threshold=0.65
            )
            
            # Get results with timeout
            try:
                results = qdrant_future.result(timeout=5.0)
            except Exception as e:
                logger.warning(f"⚠️ Qdrant search timeout: {e}")
                results = []

            # Step 4: Build context from Qdrant
            used_qdrant = len(results) > 0
            qdrant_context = self._build_context(results) if used_qdrant else ""

            # Step 5: Generate response with BOTH Neo4j history AND Qdrant context
            response = self.llm.generate_response(
                user_query=query,
                context=qdrant_context,  # Qdrant knowledge base
                history=history,          # Neo4j user history (for personal info)
                temperature=0.3
            )

            # Step 6: Detect topic
            topic = self._detect_topic(query, results)

            # Step 7: Persist conversation to Neo4j
            try:
                self.neo4j.save_conversation(
                    phone=phone,
                    user_message=query,
                    bot_reply=response,
                    topic=topic
                )
            except Exception as e:
                logger.warning(f"⚠️ Neo4j save failed: {e}")

            # Extract sources
            sources = list(set(
                r.get("source", "unknown") for r in results
            )) if used_qdrant else []

            elapsed = time.time() - start_time
            logger.info(f"⚡ Query processed in {elapsed:.2f}s | Qdrant: {used_qdrant} | Neo4j: {len(history) > 0}")

            return BotResponse(
                reply=response,
                topic=topic,
                used_rag=used_qdrant,
                source_docs=sources
            )

        except Exception as e:
            logger.error(f"❌ Query processing failed: {e}")
            return BotResponse(
                reply="Sorry, I encountered an error. Please try again.",
                topic="error",
                used_rag=False,
                source_docs=[]
            )

    def _is_greeting(self, text: str) -> bool:
        """Check if text is purely a greeting"""
        text_clean = text.lower().strip(".,!? ")
        if text_clean in GREETING_KEYWORDS:
            return True
            
        words = [w.strip(".,!?") for w in text_clean.split()]
        if len(words) <= 2 and any(w in GREETING_KEYWORDS for w in words):
            return True
            
        return False

    def _is_help_request(self, text: str) -> bool:
        """Check if text is purely requesting help"""
        text_clean = text.lower().strip(".,!? ")
        if text_clean in HELP_KEYWORDS:
            return True
            
        words = [w.strip(".,!?") for w in text_clean.split()]
        if len(words) <= 2 and any(w in HELP_KEYWORDS for w in words):
            return True
            
        return False

    def _greeting_response(self) -> BotResponse:
        """Generate welcome greeting response"""
        return BotResponse(
            reply=(
                "👋 Hello! I'm the Hawkins Cooker AI Assistant. "
                "I'm here to help you with recipes, cooking tips, safety, "
                "maintenance, and troubleshooting for Hawkins pressure cookers. "
                "What can I help you with today?"
            ),
            topic="greeting",
            used_rag=False,
            source_docs=[]
        )

    def _help_response(self) -> BotResponse:
        """Generate help menu response"""
        return BotResponse(
            reply=(
                "📖 I can help you with:\n"
                "• **Recipes & Cooking** - Tips for different dishes\n"
                "• **Safety** - Important safety guidelines\n"
                "• **Maintenance** - Cleaning and care instructions\n"
                "• **Troubleshooting** - Solutions for common issues\n"
                "• **Usage** - How to use your cooker\n\n"
                "Just ask me anything about your Hawkins cooker!"
            ),
            topic="help",
            used_rag=False,
            source_docs=[]
        )

    def _build_context(self, results: List[Dict]) -> str:
        """Build context from search results"""
        if not results:
            return ""

        context_parts = []
        for r in results:
            text = r.get("text", "")
            source = r.get("source", "")
            score = r.get("score", 0.0)

            if text:
                source_label = f" [{source}]" if source else ""
                context_parts.append(
                    f"**Relevance: {score:.2%}**{source_label}\n{text}"
                )

        return "\n\n---\n\n".join(context_parts) if context_parts else ""

    def _intent_to_category(self, intent: str) -> str:
        """Map intent to Qdrant category filter"""
        mapping = {
            "recipe": "recipe",
            "safety": "safety",
            "maintenance": "cleaning",
            "troubleshooting": "troubleshooting",
            "help_request": "usage",
            "greeting": None,
            "other": None
        }
        return mapping.get(intent)

    def _detect_topic(self, query: str, results: List[Dict]) -> str:
        """Detect conversation topic"""
        query_lower = query.lower()

        # Category keywords
        keywords = {
            "safety": ["safe", "warning", "danger", "precaution", "burn"],
            "recipe": ["cook", "recipe", "food", "dish", "prepare"],
            "maintenance": ["clean", "wash", "maintain", "care"],
            "troubleshooting": ["problem", "issue", "broken", "not working"],
            "usage": ["use", "how", "steps", "guide"]
        }

        for topic, kws in keywords.items():
            if any(kw in query_lower for kw in kws):
                return topic

        return "general"


# Singleton instance
rag_engine = RAGEngine()
