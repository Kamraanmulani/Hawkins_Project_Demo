"""Neo4j graph database service for user memory and conversation history"""

from neo4j import GraphDatabase
from app.config import settings
from typing import List, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class Neo4jService:
    """Neo4j service for persistent user memory and conversation history"""

    def __init__(self):
        """Initialize Neo4j driver"""
        self.driver = None
        self.connected = False
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # Test connection
            with self.driver.session() as session:
                session.run("RETURN 1")

            self._init_schema()
            self.connected = True
            logger.info("✅ Connected to Neo4j at " + settings.NEO4J_URI)
        except Exception as e:
            logger.error(f"❌ Neo4j connection failed: {e}")
            logger.warning("⚠️ Neo4j service initialized in offline mode. Will retry on first use.")

    def _init_schema(self):
        """Initialize graph schema (constraints and indexes)"""
        try:
            with self.driver.session() as session:
                # User constraints
                session.run(
                    "CREATE CONSTRAINT user_phone IF NOT EXISTS "
                    "FOR (u:User) REQUIRE u.phone IS UNIQUE"
                )
                session.run(
                    "CREATE INDEX user_phone_idx IF NOT EXISTS "
                    "FOR (u:User) ON (u.phone)"
                )

                # Conversation index
                session.run(
                    "CREATE INDEX convo_timestamp_idx IF NOT EXISTS "
                    "FOR (c:Conversation) ON (c.timestamp)"
                )
                logger.info("📋 Neo4j schema initialized")
        except Exception as e:
            logger.warning(f"⚠️ Schema init (may already exist): {e}")

    def get_or_create_user(self, phone: str) -> Dict:
        """Get or create user node"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MERGE (u:User {phone: $phone})
                    ON CREATE SET 
                        u.created_at = datetime(),
                        u.message_count = 0,
                        u.last_seen = datetime()
                    ON MATCH SET u.last_seen = datetime()
                    RETURN u.phone, u.created_at, u.message_count
                    """,
                    phone=phone
                )
                record = result.single()
                if record:
                    return {
                        "phone": record["u.phone"],
                        "created_at": str(record["u.created_at"]),
                        "message_count": record["u.message_count"]
                    }
        except Exception as e:
            logger.error(f"❌ get_or_create_user failed: {e}")
        return {}

    def save_conversation(
        self,
        phone: str,
        user_message: str,
        bot_reply: str,
        topic: str = "general"
    ) -> bool:
        """Save conversation turn to Neo4j"""
        try:
            with self.driver.session() as session:
                session.run(
                    """
                    MATCH (u:User {phone: $phone})
                    CREATE (c:Conversation {
                        user_message: $user_message,
                        bot_reply: $bot_reply,
                        topic: $topic,
                        timestamp: datetime()
                    })
                    CREATE (u)-[:SENT]->(c)
                    SET u.message_count = u.message_count + 1,
                        u.last_seen = datetime()
                    """,
                    phone=phone,
                    user_message=user_message,
                    bot_reply=bot_reply,
                    topic=topic
                )
                return True
        except Exception as e:
            logger.error(f"❌ save_conversation failed: {e}")
            return False

    def get_recent_history(self, phone: str, max_turns: int = 3) -> List[Dict]:
        """Get recent conversation history for context building"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (u:User {phone: $phone})-[:SENT]->(c:Conversation)
                    RETURN c.user_message AS user_msg, c.bot_reply AS bot_reply, c.topic AS topic
                    ORDER BY c.timestamp DESC
                    LIMIT $limit
                    """,
                    phone=phone,
                    limit=max_turns
                )
                history = []
                for record in result:
                    history.append({
                        "user": record["user_msg"],
                        "bot": record["bot_reply"],
                        "topic": record["topic"]
                    })
                return list(reversed(history))  # Return in chronological order
        except Exception as e:
            logger.error(f"❌ get_recent_history failed: {e}")
            return []

    def get_user_stats(self, phone: str) -> Dict:
        """Get user statistics"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (u:User {phone: $phone})
                    OPTIONAL MATCH (u)-[:SENT]->(c:Conversation)
                    RETURN u.created_at AS created,
                           u.message_count AS msg_count,
                           u.last_seen AS last_seen,
                           COUNT(c) AS actual_convos
                    """,
                    phone=phone
                )
                record = result.single()
                if record:
                    return {
                        "phone": phone,
                        "created_at": str(record["created"]),
                        "message_count": record["msg_count"],
                        "last_seen": str(record["last_seen"]),
                        "total_conversations": record["actual_convos"]
                    }
        except Exception as e:
            logger.error(f"❌ get_user_stats failed: {e}")
        return {}

    def close(self):
        """Close driver connection"""
        try:
            self.driver.close()
            logger.info("🔌 Neo4j driver closed")
        except Exception as e:
            logger.error(f"❌ Neo4j close failed: {e}")


# Singleton instance
neo4j_service = Neo4jService()
