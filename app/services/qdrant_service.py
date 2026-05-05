"""Qdrant vector database service for semantic search"""

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue
)
from openai import OpenAI
from app.config import settings
from typing import List, Dict, Any
import uuid
import logging

logger = logging.getLogger(__name__)


class QdrantService:
    """Service for Qdrant vector database operations"""

    def __init__(self):
        """Initialize Qdrant client - supports both local and cloud"""
        try:
            # Support both local and cloud Qdrant
            if settings.QDRANT_API_KEY:
                self.client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                    api_key=settings.QDRANT_API_KEY,
                    https=True
                )
            else:
                self.client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT
                )

            self.openai = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.collection = settings.QDRANT_COLLECTION
            self._ensure_collection()
            logger.info(f"🔗 Connected to Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Qdrant: {e}")
            raise

    def _ensure_collection(self):
        """Create collection if it doesn't exist"""
        try:
            existing = [c.name for c in self.client.get_collections().collections]
            if self.collection not in existing:
                self.client.create_collection(
                    collection_name=self.collection,
                    vectors_config=VectorParams(
                        size=settings.QDRANT_VECTOR_SIZE,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"✅ Created Qdrant collection: {self.collection}")
        except Exception as e:
            logger.error(f"❌ Qdrant init error: {e}")

    def embed_text(self, text: str) -> List[float]:
        """Generate embedding using OpenAI text-embedding-3-small"""
        try:
            response = self.openai.embeddings.create(
                input=text[:8000],  # Truncate to token limit
                model=settings.OPENAI_EMBEDDING_MODEL
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"❌ Embedding error: {e}")
            return []

    def upsert_chunks(self, chunks: List[Dict[str, Any]]):
        """Batch insert document chunks into Qdrant with embeddings"""
        points = []
        for chunk in chunks:
            embedding = self.embed_text(chunk["text"])
            if not embedding:
                continue
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=embedding,
                    payload={
                        "text": chunk["text"],
                        "source": chunk.get("source", "unknown"),
                        "category": chunk.get("category", "general"),
                        "page": chunk.get("page", 0)
                    }
                )
            )

        if points:
            self.client.upsert(
                collection_name=self.collection,
                points=points
            )
            logger.info(f"✅ Inserted {len(points)} chunks into Qdrant")

    def search(
        self,
        query: str,
        top_k: int = 5,
        category_filter: str = None,
        score_threshold: float = 0.55
    ) -> List[Dict]:
        """Semantic similarity search in Qdrant"""
        try:
            query_vector = self.embed_text(query)
            if not query_vector:
                return []

            search_filter = None
            if category_filter:
                search_filter = Filter(
                    must=[FieldCondition(
                        key="category",
                        match=MatchValue(value=category_filter)
                    )]
                )

            results = self.client.search(
                collection_name=self.collection,
                query_vector=query_vector,
                limit=top_k,
                query_filter=search_filter,
                with_payload=True,
                score_threshold=score_threshold
            )

            return [
                {
                    "text": r.payload["text"],
                    "source": r.payload.get("source", ""),
                    "category": r.payload.get("category", ""),
                    "page": r.payload.get("page", 0),
                    "score": round(r.score, 4)
                }
                for r in results
            ]
        except Exception as e:
            logger.error(f"❌ Search error: {e}")
            return []

    def get_collection_info(self) -> Dict:
        """Get vector count and collection stats"""
        try:
            info = self.client.get_collection(self.collection)
            return {
                "collection_name": self.collection,
                "vectors_count": info.vectors_count,
                "status": info.status
            }
        except Exception as e:
            logger.error(f"❌ Collection info error: {e}")
            return {}


# Singleton instance
qdrant_service = QdrantService()
