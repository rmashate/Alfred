"""Unit tests for RecipeService."""

import pytest
import json
from unittest.mock import patch, Mock
from services.recipe_service import RecipeService, RecipeGenerationError


class TestRecipeService:
    """Tests for the RecipeService class."""

    def test_init_with_api_key(self):
        """Test initialization with explicit API key."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            service = RecipeService(api_key="test-key")
            mock_openai.assert_called_once_with(api_key="test-key")

    def test_init_without_api_key_uses_env(self):
        """Test initialization uses environment variable."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            with patch.dict("os.environ", {"OPENAI_API_KEY": "env-key"}):
                service = RecipeService()
                mock_openai.assert_called_once_with(api_key="env-key")

    def test_init_without_api_key_raises_error(self):
        """Test that missing API key raises RecipeGenerationError."""
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(RecipeGenerationError) as exc_info:
                RecipeService()
            assert exc_info.value.error_type == "configuration_error"

    def test_generate_recipe_calls_openai(self, mock_openai_response):
        """Test that generate_recipe calls OpenAI API."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_openai_response
            mock_openai.return_value = mock_client

            service = RecipeService(api_key="test-key")
            result = service.generate_recipe(["chicken", "rice"], {"cuisine": "asian"})

            mock_client.chat.completions.create.assert_called_once()
            assert "name" in result

    def test_generate_recipe_with_empty_preferences(self, mock_openai_response):
        """Test recipe generation with empty preferences."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_openai_response
            mock_openai.return_value = mock_client

            service = RecipeService(api_key="test-key")
            result = service.generate_recipe(["pasta"], {})

            assert "name" in result

    def test_generate_recipe_with_none_preferences(self, mock_openai_response):
        """Test recipe generation with None preferences."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_openai_response
            mock_openai.return_value = mock_client

            service = RecipeService(api_key="test-key")
            result = service.generate_recipe(["pasta"], None)

            assert "name" in result

    def test_build_prompt_includes_ingredients(self):
        """Test that prompt includes all ingredients."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            prompt = service._build_prompt(["chicken", "rice", "broccoli"], "asian", "none")

            assert "chicken" in prompt
            assert "rice" in prompt
            assert "broccoli" in prompt

    def test_build_prompt_includes_cuisine(self):
        """Test that prompt includes cuisine preference."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            prompt = service._build_prompt(["chicken"], "italian", "none")

            assert "italian" in prompt

    def test_build_prompt_includes_dietary(self):
        """Test that prompt includes dietary restriction."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            prompt = service._build_prompt(["tofu"], "any", "vegan")

            assert "vegan" in prompt

    def test_parse_response_valid_json(self):
        """Test parsing valid JSON response."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            response = '{"name": "Test Recipe", "ingredients": [], "instructions": ["Step 1"]}'
            result = service._parse_response(response)

            assert result["name"] == "Test Recipe"

    def test_parse_response_with_markdown_code_block(self):
        """Test parsing response with markdown code block."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            response = '```json\n{"name": "Test Recipe", "ingredients": [], "instructions": ["Step 1"]}\n```'
            result = service._parse_response(response)

            assert result["name"] == "Test Recipe"

    def test_parse_response_with_simple_code_block(self):
        """Test parsing response with simple code block."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")
            response = '```\n{"name": "Test Recipe", "ingredients": [], "instructions": ["Step 1"]}\n```'
            result = service._parse_response(response)

            assert result["name"] == "Test Recipe"

    def test_parse_response_invalid_json_raises_error(self):
        """Test that invalid JSON raises RecipeGenerationError."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")

            with pytest.raises(RecipeGenerationError) as exc_info:
                service._parse_response("not valid json")
            assert exc_info.value.error_type == "parse_error"

    def test_parse_response_missing_required_fields_raises_error(self):
        """Test that missing required fields raises RecipeGenerationError."""
        with patch("services.recipe_service.OpenAI"):
            service = RecipeService(api_key="test-key")

            with pytest.raises(RecipeGenerationError) as exc_info:
                service._parse_response('{"name": "Test"}')  # missing ingredients and instructions
            assert exc_info.value.error_type == "incomplete_recipe"

    def test_openai_called_with_correct_model(self, mock_openai_response):
        """Test that OpenAI is called with correct model."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_openai_response
            mock_openai.return_value = mock_client

            service = RecipeService(api_key="test-key")
            service.generate_recipe(["chicken"], {})

            call_args = mock_client.chat.completions.create.call_args
            assert call_args.kwargs["model"] == "gpt-3.5-turbo"

    def test_openai_called_with_system_message(self, mock_openai_response):
        """Test that OpenAI is called with system message."""
        with patch("services.recipe_service.OpenAI") as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_openai_response
            mock_openai.return_value = mock_client

            service = RecipeService(api_key="test-key")
            service.generate_recipe(["chicken"], {})

            call_args = mock_client.chat.completions.create.call_args
            messages = call_args.kwargs["messages"]
            assert messages[0]["role"] == "system"
            assert "chef" in messages[0]["content"].lower()
