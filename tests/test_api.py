"""Integration tests for API endpoints."""

import pytest
import json
import os
from unittest.mock import patch, Mock


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check_returns_200(self, client):
        """Test health check returns 200 status."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_check_returns_healthy_status(self, client):
        """Test health check returns healthy status."""
        response = client.get("/health")
        data = json.loads(response.data)
        assert data["status"] == "healthy"
        assert data["service"] == "Alfred Recipe Generator"


class TestGenerateRecipeEndpoint:
    """Tests for the recipe generation endpoint."""

    def test_generate_recipe_with_valid_request(self, client, mock_openai_response, sample_valid_request):
        """Test recipe generation with valid request."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("services.recipe_service.OpenAI") as mock_openai:
                mock_client = Mock()
                mock_client.chat.completions.create.return_value = mock_openai_response
                mock_openai.return_value = mock_client

                response = client.post(
                    "/api/recipes/generate",
                    data=json.dumps(sample_valid_request),
                    content_type="application/json"
                )

                assert response.status_code == 200
                data = json.loads(response.data)
                assert "name" in data
                assert "ingredients" in data
                assert "instructions" in data

    def test_generate_recipe_with_minimal_request(self, client, mock_openai_response, sample_minimal_request):
        """Test recipe generation with minimal request."""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("services.recipe_service.OpenAI") as mock_openai:
                mock_client = Mock()
                mock_client.chat.completions.create.return_value = mock_openai_response
                mock_openai.return_value = mock_client

                response = client.post(
                    "/api/recipes/generate",
                    data=json.dumps(sample_minimal_request),
                    content_type="application/json"
                )

                assert response.status_code == 200

    def test_generate_recipe_missing_ingredients_returns_400(self, client):
        """Test that missing ingredients returns 400."""
        response = client.post(
            "/api/recipes/generate",
            data=json.dumps({"preferences": {"cuisine": "italian"}}),
            content_type="application/json"
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert data["error"] == "Validation Error"
        assert "ingredients" in data["message"].lower()

    def test_generate_recipe_empty_ingredients_returns_400(self, client):
        """Test that empty ingredients list returns 400."""
        response = client.post(
            "/api/recipes/generate",
            data=json.dumps({"ingredients": []}),
            content_type="application/json"
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert data["error"] == "Validation Error"

    def test_generate_recipe_invalid_cuisine_returns_400(self, client):
        """Test that invalid cuisine returns 400."""
        response = client.post(
            "/api/recipes/generate",
            data=json.dumps({
                "ingredients": ["chicken"],
                "preferences": {"cuisine": "martian"}
            }),
            content_type="application/json"
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert "unsupported" in data["message"].lower()

    def test_generate_recipe_invalid_dietary_returns_400(self, client):
        """Test that invalid dietary returns 400."""
        response = client.post(
            "/api/recipes/generate",
            data=json.dumps({
                "ingredients": ["chicken"],
                "preferences": {"dietary": "invalid"}
            }),
            content_type="application/json"
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert "unsupported" in data["message"].lower()

    def test_generate_recipe_non_json_returns_error(self, client):
        """Test that non-JSON body returns error."""
        response = client.post(
            "/api/recipes/generate",
            data="not json",
            content_type="application/json"
        )

        # Flask returns 400 for malformed JSON with application/json content type
        assert response.status_code == 400

    def test_generate_recipe_uses_post_method(self, client):
        """Test that GET method is not allowed."""
        response = client.get("/api/recipes/generate")
        assert response.status_code == 405

    def test_generate_recipe_special_chars_in_ingredients_rejected(self, client):
        """Test that special characters in ingredients are rejected."""
        response = client.post(
            "/api/recipes/generate",
            data=json.dumps({
                "ingredients": ["chicken<script>alert('xss')</script>"]
            }),
            content_type="application/json"
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert "invalid characters" in data["message"].lower()

    def test_generate_recipe_rate_limit_returns_429(self, client, sample_valid_request):
        """Test that rate limit error returns 429."""
        from openai import RateLimitError

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("services.recipe_service.OpenAI") as mock_openai:
                mock_client = Mock()
                mock_client.chat.completions.create.side_effect = RateLimitError(
                    "Rate limit exceeded",
                    response=Mock(status_code=429),
                    body=None
                )
                mock_openai.return_value = mock_client

                response = client.post(
                    "/api/recipes/generate",
                    data=json.dumps(sample_valid_request),
                    content_type="application/json"
                )

                assert response.status_code == 429
                data = json.loads(response.data)
                assert data["error_type"] == "rate_limit"

    def test_generate_recipe_api_error_returns_502(self, client, sample_valid_request):
        """Test that API connection error returns 502."""
        from openai import APIConnectionError

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("services.recipe_service.OpenAI") as mock_openai:
                mock_client = Mock()
                mock_client.chat.completions.create.side_effect = APIConnectionError(
                    request=Mock()
                )
                mock_openai.return_value = mock_client

                response = client.post(
                    "/api/recipes/generate",
                    data=json.dumps(sample_valid_request),
                    content_type="application/json"
                )

                assert response.status_code == 502
                data = json.loads(response.data)
                assert data["error_type"] == "connection_error"

    def test_generate_recipe_missing_api_key_returns_503(self, client, sample_valid_request):
        """Test that missing API key returns 503."""
        with patch.dict(os.environ, {}, clear=True):
            # Ensure OPENAI_API_KEY is not set
            if "OPENAI_API_KEY" in os.environ:
                del os.environ["OPENAI_API_KEY"]

            response = client.post(
                "/api/recipes/generate",
                data=json.dumps(sample_valid_request),
                content_type="application/json"
            )

            assert response.status_code == 503
            data = json.loads(response.data)
            assert data["error_type"] == "configuration_error"
