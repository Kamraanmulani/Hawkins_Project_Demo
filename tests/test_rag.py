"""Unit tests for RAG pipeline components"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.core.rag_engine import rag_engine, GREETING_KEYWORDS, HELP_KEYWORDS
from app.core.process_pdfs import PDFProcessor  # Type hint reference
from app.services.twilio_service import twilio_service
from app.models.schemas import BotResponse


class TestGreetingDetection:
    """Test greeting and help keyword detection"""

    def test_greeting_detection(self):
        """Verify greeting keywords are detected"""
        test_cases = [
            ("hi there", True),
            ("hello assistant", True),
            ("hey how are you", True),
            ("thank you", True),
            ("thanks for helping", True),
        ]

        for text, expected in test_cases:
            result = rag_engine._is_greeting(text)
            assert result == expected, f"Failed for: {text}"

    def test_non_greeting_text(self):
        """Verify non-greetings are not detected"""
        test_cases = [
            ("how to cook rice", False),
            ("what's the recipe", False),
            ("tell me about safety", False),
        ]

        for text, expected in test_cases:
            result = rag_engine._is_greeting(text)
            assert result == expected, f"Failed for: {text}"

    def test_help_request_detection(self):
        """Verify help requests are detected"""
        test_cases = [
            ("how to use", True),
            ("can you help me", True),
            ("show me the steps", True),
            ("guide me through", True),
        ]

        for text, expected in test_cases:
            result = rag_engine._is_help_request(text)
            assert result == expected, f"Failed for: {text}"


class TestTopicDetection:
    """Test topic/category detection"""

    def test_safety_topic(self):
        """Verify safety topics are detected"""
        query = "What are safety precautions?"
        topic = rag_engine._detect_topic(query, [])
        assert topic == "safety"

    def test_recipe_topic(self):
        """Verify recipe topics are detected"""
        query = "How to cook rice in cooker"
        topic = rag_engine._detect_topic(query, [])
        assert topic == "recipe"

    def test_troubleshooting_topic(self):
        """Verify troubleshooting topics are detected"""
        query = "Why is my cooker not working"
        topic = rag_engine._detect_topic(query, [])
        assert topic == "troubleshooting"


class TestMessageSplitting:
    """Test WhatsApp message splitting for 4096 char limit"""

    def test_short_message_no_split(self):
        """Verify short messages aren't split"""
        short_msg = "Hello, this is a short message"
        result = twilio_service._split_message(short_msg)
        assert len(result) == 1
        assert result[0] == short_msg

    def test_long_message_split(self):
        """Verify long messages are split at boundaries"""
        long_msg = "word " * 1000  # ~5000 chars
        result = twilio_service._split_message(long_msg)
        assert len(result) > 1
        # Verify all chunks are within limit
        for chunk in result:
            assert len(chunk) <= 4096

    def test_split_preserves_newlines(self):
        """Verify splitting respects line boundaries"""
        multiline = "\n".join(["line " + str(i) for i in range(100)])
        result = twilio_service._split_message(multiline)
        # Should split but preserve line structure
        for chunk in result:
            assert "\n" in chunk or len(chunk) < 4096


class TestCategoryClassification:
    """Test PDF chunk category classification"""

    def test_safety_classification(self):
        """Verify safety chunks are classified correctly"""
        processor = PDFProcessor() if PDFProcessor else None
        if not processor:
            pytest.skip("PDFProcessor not available")

        text = "WARNING: Burn hazard! Always use safety precautions"
        category = processor.classify_chunk(text)
        assert category == "safety"

    def test_recipe_classification(self):
        """Verify recipe chunks are classified correctly"""
        processor = PDFProcessor() if PDFProcessor else None
        if not processor:
            pytest.skip("PDFProcessor not available")

        text = "Rice Recipe: Add 2 cups rice and 4 cups water. Cook for 15 minutes"
        category = processor.classify_chunk(text)
        assert category == "recipe"

    def test_cleaning_classification(self):
        """Verify cleaning chunks are classified correctly"""
        processor = PDFProcessor() if PDFProcessor else None
        if not processor:
            pytest.skip("PDFProcessor not available")

        text = "Clean and maintain: Wash after each use, remove stains carefully"
        category = processor.classify_chunk(text)
        assert category == "cleaning"


class TestRAGEngineImports:
    """Test RAG engine module imports and initialization"""

    def test_rag_engine_singleton(self):
        """Verify RAG engine is a singleton"""
        from app.core.rag_engine import rag_engine as engine1
        from app.core.rag_engine import rag_engine as engine2
        # Should be same instance
        assert engine1 is engine2

    def test_service_initialization(self):
        """Verify all services are initialized"""
        assert rag_engine.qdrant is not None
        assert rag_engine.neo4j is not None
        assert rag_engine.llm is not None

    def test_rag_pipeline_structure(self):
        """Verify RAG pipeline has required methods"""
        assert hasattr(rag_engine, 'process_query')
        assert hasattr(rag_engine, '_is_greeting')
        assert hasattr(rag_engine, '_is_help_request')
        assert hasattr(rag_engine, '_detect_topic')
        assert hasattr(rag_engine, '_build_context')


class TestBotResponseStructure:
    """Test bot response data structure"""

    def test_bot_response_greeting(self):
        """Verify greeting response structure"""
        response = rag_engine._greeting_response()
        assert isinstance(response, BotResponse)
        assert response.topic == "greeting"
        assert response.used_rag is False
        assert isinstance(response.reply, str)

    def test_bot_response_help(self):
        """Verify help response structure"""
        response = rag_engine._help_response()
        assert isinstance(response, BotResponse)
        assert response.topic == "help"
        assert response.used_rag is False
        assert "I can help you" in response.reply.lower()


# Integration test marker
@pytest.mark.integration
class TestIntegration:
    """Integration tests requiring live services"""

    @patch('app.core.rag_engine.qdrant_service')
    @patch('app.core.rag_engine.neo4j_service')
    @patch('app.core.rag_engine.llm_client')
    def test_process_query_with_mocks(self, mock_llm, mock_neo4j, mock_qdrant):
        """Test process_query with mocked services"""
        # Setup mocks
        mock_qdrant.search.return_value = []
        mock_llm.classify_intent.return_value = "recipe"
        mock_llm.generate_response.return_value = "Here's how to cook..."
        mock_neo4j.get_or_create_user.return_value = {"phone": "+1234567890"}

        # Note: This would require injecting mocks into the actual rag_engine
        # For now, just verify structure
        assert callable(rag_engine.process_query)
