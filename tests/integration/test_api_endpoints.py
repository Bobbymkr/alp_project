from fastapi.testclient import TestClient
from api.app import app
import os
import pytest

# Set expected API key for tests
os.environ["ALP_API_KEY"] = "sk-alp-test-key-for-integration"

from api.core.state import app_state
app_state.initialized = True

client = TestClient(app, base_url="http://localhost:8000")

def test_health_requires_no_auth():
    """Health endpoint must be public for load balancers/docker."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_status_requires_auth():
    """Status endpoint must prevent unauthorized access."""
    response = client.get("/status")
    assert response.status_code == 403

def test_status_accepts_valid_key():
    """Status endpoint should accept our configured test key."""
    response = client.get("/status", headers={"X-API-Key": "sk-alp-test-key-for-integration"})
    assert response.status_code == 200

def test_chat_requires_auth():
    """Chat endpoint must be protected."""
    response = client.post("/chat", json={"question": "What is ALP?", "stream": False})
    assert response.status_code == 403
    
def test_chat_valid_auth_empty_question():
    """Chat with auth but no question should return 422 Unprocessable Entity."""
    response = client.post(
        "/chat", 
        headers={"X-API-Key": "sk-alp-test-key-for-integration"},
        json={"question": ""}
    )
    # The Pydantic model might catch the empty string, or it might be a 400
    assert response.status_code in (400, 422)

def test_docs_publicly_accessible():
    """Swagger UI must be accessible (though it needs a key for interactive use)."""
    response = client.get("/docs")
    assert response.status_code == 200
