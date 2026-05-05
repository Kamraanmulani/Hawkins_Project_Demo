"""Test WhatsApp webhook"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_webhook_invalid_request():
    """Test webhook with invalid request"""
    response = client.post("/api/webhook/whatsapp", data={})
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_webhook_valid_request():
    """Test webhook with valid request"""
    data = {
        "From": "whatsapp:+1234567890",
        "To": "whatsapp:+1234567890",
        "Body": "Hello",
        "MessageSid": "SM1234567890",
    }
    response = client.post("/api/webhook/whatsapp", data=data)
    assert response.status_code == 200
    assert "xml" in response.headers["content-type"]
