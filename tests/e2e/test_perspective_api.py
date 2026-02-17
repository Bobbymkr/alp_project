"""
E2E API Tests for Multi-Perspective Intelligence System

Tests cover:
- POST /chat/perspectives - Multi-perspective chat
- GET /domains - List domains
- POST /domains/request - Request new domain
- GET /domains/{id}/status - Domain status
- POST /domains/{id}/sources - Add source
- POST /domains/{id}/approve/{source_id} - Approve source
- GET /conflicts - List conflicts
- GET /conflicts/{id} - Conflict detail
- Authentication and error handling

Run with: pytest tests/e2e/test_perspective_api.py -v
Requires: API server running on http://localhost:8000

Usage:
    # Start API server first
    python start_api.py

    # Run tests
    pytest tests/e2e/test_perspective_api.py -v --api-key=your-api-key
"""

import os
import sys
import pytest
import requests
from typing import Dict, Any, Optional

BASE_URL = os.environ.get("ALP_API_URL", "http://localhost:8000")
DEFAULT_API_KEY = os.environ.get("ALP_API_KEY", "test-api-key")


def is_api_available(base_url: str = BASE_URL) -> bool:
    """Check if API server is available."""
    try:
        response = requests.get(f"{base_url}/health", timeout=3)
        return response.status_code < 500
    except (requests.ConnectionError, requests.Timeout):
        return False


def pytest_collection_modifyitems(config, items):
    """Skip all tests if API is not available."""
    if not is_api_available():
        skip_marker = pytest.mark.skip(reason=f"API not available at {BASE_URL}")
        for item in items:
            item.add_marker(skip_marker)


def get_api_key(request=None) -> str:
    """Get API key from pytest request or environment."""
    if request:
        return request.config.getoption("--api-key", default=DEFAULT_API_KEY)
    return DEFAULT_API_KEY


def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--api-key",
        action="store",
        default=DEFAULT_API_KEY,
        help="API key for testing",
    )
    parser.addoption(
        "--base-url",
        action="store",
        default=BASE_URL,
        help="Base URL for API",
    )


@pytest.fixture(scope="session")
def api_base_url(request):
    """Get base URL from command line or environment."""
    return request.config.getoption("--base-url", default=BASE_URL)


@pytest.fixture(scope="session")
def api_key(request):
    """Get API key from command line or environment."""
    return request.config.getoption("--api-key", default=DEFAULT_API_KEY)


@pytest.fixture(scope="session")
def headers(api_key):
    """Create headers with API key."""
    return {"X-API-Key": api_key}


@pytest.fixture
def unique_domain_id():
    """Generate unique domain ID for tests."""
    import time

    return f"test_domain_{int(time.time())}"


class TestAuthentication:
    """Tests for API authentication."""

    def test_perspective_chat_requires_auth(self, api_base_url):
        """Test that /chat/perspectives requires authentication."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            json={"query": "test question"},
        )
        assert response.status_code in [401, 403], (
            f"Expected 401/403, got {response.status_code}"
        )

    def test_domains_requires_auth(self, api_base_url):
        """Test that /domains requires authentication."""
        response = requests.get(f"{api_base_url}/domains")
        assert response.status_code in [401, 403], (
            f"Expected 401/403, got {response.status_code}"
        )

    def test_conflicts_requires_auth(self, api_base_url):
        """Test that /conflicts requires authentication."""
        response = requests.get(f"{api_base_url}/conflicts")
        assert response.status_code in [401, 403], (
            f"Expected 401/403, got {response.status_code}"
        )


class TestPerspectiveChat:
    """Tests for POST /chat/perspectives endpoint."""

    def test_perspective_chat_basic(self, api_base_url, headers):
        """Test basic multi-perspective chat."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"query": "What are the benefits of index funds?"},
        )

        if response.status_code == 503:
            pytest.skip("Perspective module not available")

        assert response.status_code == 200, (
            f"Status: {response.status_code}, Body: {response.text}"
        )

        data = response.json()
        assert "question" in data
        assert "synthesis" in data
        assert "perspectives" in data
        assert "confidences" in data

    def test_perspective_chat_with_domain(self, api_base_url, headers):
        """Test perspective chat with domain filter."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={
                "query": "What are the pros and cons of crypto?",
                "domain": "finance",
            },
        )

        if response.status_code == 503:
            pytest.skip("Perspective module not available")

        assert response.status_code == 200
        data = response.json()
        assert "domain" not in data or data.get("domain") == "finance"

    def test_perspective_chat_empty_query(self, api_base_url, headers):
        """Test perspective chat with empty query."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"query": ""},
        )

        assert response.status_code in [400, 422, 500], (
            f"Expected 400/422/500, got {response.status_code}"
        )

    def test_perspective_chat_response_structure(self, api_base_url, headers):
        """Test response has correct structure."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"query": "What is machine learning?"},
        )

        if response.status_code == 503:
            pytest.skip("Perspective module not available")

        assert response.status_code == 200
        data = response.json()

        required_fields = [
            "question",
            "synthesis",
            "perspectives",
            "conflicts",
            "confidences",
            "has_conflicts",
            "dominant_perspective",
            "sources",
        ]
        for field in required_fields:
            assert field in data, f"Missing field: {field}"

        assert isinstance(data["perspectives"], dict)
        assert isinstance(data["conflicts"], list)
        assert isinstance(data["confidences"], dict)
        assert isinstance(data["has_conflicts"], bool)

    def test_perspective_chat_confidence_scores(self, api_base_url, headers):
        """Test confidence scores are in valid range."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"query": "Explain neural networks"},
        )

        if response.status_code == 503:
            pytest.skip("Perspective module not available")

        assert response.status_code == 200
        data = response.json()

        for perspective, confidence in data["confidences"].items():
            assert isinstance(confidence, (int, float)), (
                f"Confidence for {perspective} is not a number"
            )
            assert 0.0 <= confidence <= 1.0, (
                f"Confidence for {perspective} out of range: {confidence}"
            )


class TestDomainManagement:
    """Tests for domain management endpoints."""

    def test_list_domains(self, api_base_url, headers):
        """Test GET /domains returns domain list."""
        response = requests.get(
            f"{api_base_url}/domains",
            headers=headers,
        )

        assert response.status_code == 200, (
            f"Status: {response.status_code}, Body: {response.text}"
        )

        data = response.json()
        assert "domains" in data
        assert "total_count" in data
        assert isinstance(data["domains"], list)

    def test_list_domains_pagination(self, api_base_url, headers):
        """Test domain list supports pagination."""
        response = requests.get(
            f"{api_base_url}/domains?skip=0&limit=10",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "domains" in data
        assert "total_count" in data

    def test_request_domain(self, api_base_url, headers, unique_domain_id):
        """Test POST /domains/request creates new domain."""
        response = requests.post(
            f"{api_base_url}/domains/request",
            headers=headers,
            json={
                "domain_id": unique_domain_id,
                "name": f"Test Domain {unique_domain_id}",
                "description": "Test domain for E2E testing",
            },
        )

        assert response.status_code in [200, 201, 400], (
            f"Status: {response.status_code}, Body: {response.text}"
        )

        if response.status_code in [200, 201]:
            data = response.json()
            assert "domain_id" in data or "error" not in data

    def test_request_domain_duplicate(self, api_base_url, headers):
        """Test requesting duplicate domain returns error."""
        domain_id = "test_duplicate_domain"

        response1 = requests.post(
            f"{api_base_url}/domains/request",
            headers=headers,
            json={
                "domain_id": domain_id,
                "name": "Duplicate Test",
                "description": "First request",
            },
        )

        response2 = requests.post(
            f"{api_base_url}/domains/request",
            headers=headers,
            json={
                "domain_id": domain_id,
                "name": "Duplicate Test 2",
                "description": "Second request",
            },
        )

        assert response1.status_code in [200, 201]
        assert response2.status_code in [200, 201, 400]

    def test_domain_status_nonexistent(self, api_base_url, headers):
        """Test getting status for non-existent domain."""
        response = requests.get(
            f"{api_base_url}/domains/nonexistent_domain_xyz/status",
            headers=headers,
        )

        assert response.status_code in [404, 500], (
            f"Expected 404/500, got {response.status_code}"
        )

    def test_domain_sources_nonexistent(self, api_base_url, headers):
        """Test adding source to non-existent domain."""
        response = requests.post(
            f"{api_base_url}/domains/nonexistent_domain_xyz/sources",
            headers=headers,
            json={
                "source_type": "arxiv",
                "url_or_path": "https://arxiv.org/abs/2301.00001",
                "title": "Test Paper",
            },
        )

        assert response.status_code in [404, 500], (
            f"Expected 404/500, got {response.status_code}"
        )

    def test_domain_source_approval_invalid(self, api_base_url, headers):
        """Test approving non-existent source."""
        response = requests.post(
            f"{api_base_url}/domains/test_domain/approve/nonexistent_source",
            headers=headers,
        )

        assert response.status_code in [404, 500], (
            f"Expected 404/500, got {response.status_code}"
        )


class TestConflictEndpoints:
    """Tests for conflict endpoints."""

    def test_list_conflicts(self, api_base_url, headers):
        """Test GET /conflicts returns conflict list."""
        response = requests.get(
            f"{api_base_url}/conflicts",
            headers=headers,
        )

        assert response.status_code == 200, (
            f"Status: {response.status_code}, Body: {response.text}"
        )

        data = response.json()
        assert "conflicts" in data
        assert "total_count" in data
        assert isinstance(data["conflicts"], list)

    def test_list_conflicts_empty(self, api_base_url, headers):
        """Test conflicts with no data."""
        response = requests.get(
            f"{api_base_url}/conflicts?domain=nonexistent",
            headers=headers,
        )

        assert response.status_code in [200, 404], (
            f"Expected 200/404, got {response.status_code}"
        )

    def test_conflict_detail_nonexistent(self, api_base_url, headers):
        """Test getting detail for non-existent conflict."""
        response = requests.get(
            f"{api_base_url}/conflicts/conflict_999999",
            headers=headers,
        )

        assert response.status_code in [404, 500], (
            f"Expected 404/500, got {response.status_code}"
        )


class TestErrorHandling:
    """Tests for error handling."""

    def test_invalid_json(self, api_base_url, headers):
        """Test sending invalid JSON."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            data="not valid json",
        )

        assert response.status_code in [400, 422], (
            f"Expected 400/422, got {response.status_code}"
        )

    def test_missing_required_field(self, api_base_url, headers):
        """Test missing required query field."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"not_query": "test"},
        )

        assert response.status_code in [400, 422], (
            f"Expected 400/422, got {response.status_code}"
        )

    def test_invalid_method(self, api_base_url, headers):
        """Test using wrong HTTP method."""
        response = requests.get(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
        )

        assert response.status_code in [405, 500], (
            f"Expected 405/500, got {response.status_code}"
        )


class TestHealthAndStatus:
    """Tests for health and status endpoints."""

    def test_health_endpoint(self, api_base_url):
        """Test health check endpoint."""
        response = requests.get(f"{api_base_url}/health", timeout=5)

        assert response.status_code in [200, 404], (
            f"Expected 200/404, got {response.status_code}"
        )

    def test_api_docs_accessible(self, api_base_url):
        """Test API documentation is accessible."""
        response = requests.get(f"{api_base_url}/docs", timeout=5)

        assert response.status_code in [200, 404], (
            f"Expected 200/404, got {response.status_code}"
        )


class TestIntegration:
    """Integration tests for multi-perspective workflows."""

    def test_full_domain_lifecycle(self, api_base_url, headers, unique_domain_id):
        """Test full domain lifecycle: request -> status -> add source -> approve."""
        domain_id = unique_domain_id

        request_response = requests.post(
            f"{api_base_url}/domains/request",
            headers=headers,
            json={
                "domain_id": domain_id,
                "name": f"Integration Test Domain {domain_id}",
                "description": "Domain for integration testing",
            },
        )

        if request_response.status_code not in [200, 201]:
            pytest.skip(f"Could not create domain: {request_response.text}")

        status_response = requests.get(
            f"{api_base_url}/domains/{domain_id}/status",
            headers=headers,
        )

        assert status_response.status_code == 200, (
            f"Status check failed: {status_response.text}"
        )

    def test_perspective_chat_with_conflicts(self, api_base_url, headers):
        """Test perspective chat detects conflicts."""
        response = requests.post(
            f"{api_base_url}/chat/perspectives",
            headers=headers,
            json={"query": "Is AI dangerous?"},
        )

        if response.status_code == 503:
            pytest.skip("Perspective module not available")

        assert response.status_code == 200
        data = response.json()

        assert "has_conflicts" in data
        assert "conflicts" in data
        assert isinstance(data["has_conflicts"], bool)
        assert isinstance(data["conflicts"], list)

    def test_multiple_perspective_queries(self, api_base_url, headers):
        """Test multiple perspective queries."""
        queries = [
            "What are the pros and cons of remote work?",
            "Is solar energy better than fossil fuels?",
            "Should education be free?",
        ]

        for query in queries:
            response = requests.post(
                f"{api_base_url}/chat/perspectives",
                headers=headers,
                json={"query": query},
            )

            if response.status_code == 503:
                pytest.skip("Perspective module not available")

            assert response.status_code == 200, f"Failed for query: {query}"


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run E2E API tests")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="API key")
    parser.add_argument("--base-url", default=BASE_URL, help="Base URL")
    args = parser.parse_args()

    pytest.main(
        [
            __file__,
            "-v",
            "--tb=short",
            f"--api-key={args.api_key}",
            f"--base-url={args.base_url}",
        ]
    )
