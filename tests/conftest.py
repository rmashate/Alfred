"""Pytest configuration and fixtures."""

import pytest
from unittest.mock import Mock, patch
import app as app_module


@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    app_module.app.config["TESTING"] = True
    # Reset the global recipe_service to None before each test
    app_module.recipe_service = None
    with app_module.app.test_client() as client:
        yield client
    # Clean up after test
    app_module.recipe_service = None


@pytest.fixture
def mock_openai_response():
    """Create a mock OpenAI response."""
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message.content = '''{
        "name": "Test Recipe",
        "description": "A delicious test recipe",
        "servings": 4,
        "prep_time": "10 minutes",
        "cook_time": "20 minutes",
        "total_time": "30 minutes",
        "difficulty": "easy",
        "ingredients": [
            {"item": "chicken", "amount": "500", "unit": "g", "notes": "diced"}
        ],
        "instructions": [
            "Prepare the ingredients",
            "Cook everything together"
        ],
        "nutrition": {
            "calories": "350 kcal",
            "protein": "25g",
            "carbs": "30g",
            "fat": "15g"
        },
        "tips": ["Serve hot"],
        "tags": ["quick", "healthy"]
    }'''
    return mock_response


@pytest.fixture
def sample_valid_request():
    """Sample valid recipe request data."""
    return {
        "ingredients": ["chicken", "rice", "broccoli"],
        "preferences": {
            "cuisine": "asian",
            "dietary": "low-carb"
        }
    }


@pytest.fixture
def sample_minimal_request():
    """Sample minimal valid recipe request data."""
    return {
        "ingredients": ["pasta"]
    }


@pytest.fixture
def mock_recipe_service(mock_openai_response):
    """Create a mock recipe service."""
    with patch("services.recipe_service.OpenAI") as mock_openai:
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_openai_response
        mock_openai.return_value = mock_client
        yield mock_openai
