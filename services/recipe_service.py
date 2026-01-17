"""
Recipe Service Module

Handles recipe generation using OpenAI's API.
"""

import json
import logging
import os
from typing import Optional
from openai import OpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError


# Configure logging
logger = logging.getLogger(__name__)


class RecipeGenerationError(Exception):
    """Custom exception for recipe generation errors."""

    def __init__(self, message: str, error_type: str = "generation_error", retry_after: Optional[int] = None):
        self.message = message
        self.error_type = error_type
        self.retry_after = retry_after
        super().__init__(self.message)


class RecipeService:
    """Service class for generating recipes using OpenAI."""

    SUPPORTED_CUISINES = [
        "american", "asian", "chinese", "french", "indian", "italian",
        "japanese", "korean", "mediterranean", "mexican", "thai", "any"
    ]

    SUPPORTED_DIETARY = [
        "none", "vegetarian", "vegan", "gluten-free", "dairy-free",
        "keto", "low-carb", "paleo", "nut-free"
    ]

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the RecipeService.

        Args:
            api_key: OpenAI API key. If not provided, reads from OPENAI_API_KEY env var.

        Raises:
            RecipeGenerationError: If no API key is provided or found.
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RecipeGenerationError(
                "OpenAI API key not configured. Please set OPENAI_API_KEY environment variable.",
                error_type="configuration_error"
            )
        self.client = OpenAI(api_key=self.api_key)

    def generate_recipe(self, ingredients: list, preferences: Optional[dict] = None) -> dict:
        """
        Generate a recipe based on ingredients and preferences.

        Args:
            ingredients: List of available ingredients
            preferences: Optional dictionary with cuisine and dietary preferences

        Returns:
            Dictionary containing the generated recipe

        Raises:
            RecipeGenerationError: If recipe generation fails
        """
        preferences = preferences or {}
        cuisine = preferences.get("cuisine", "any")
        dietary = preferences.get("dietary", "none")

        prompt = self._build_prompt(ingredients, cuisine, dietary)

        try:
            response = self._call_openai(prompt)
            recipe = self._parse_response(response)
            return recipe
        except RecipeGenerationError:
            raise
        except Exception as e:
            logger.exception("Unexpected error during recipe generation")
            raise RecipeGenerationError(
                "An unexpected error occurred while generating the recipe. Please try again.",
                error_type="unexpected_error"
            ) from e

    def _build_prompt(self, ingredients: list, cuisine: str, dietary: str) -> str:
        """Build the prompt for recipe generation."""
        ingredients_str = ", ".join(ingredients)

        return f"""Create a detailed recipe using these main ingredients: {ingredients_str}.

Cuisine style: {cuisine}
Dietary requirements: {dietary}

You may suggest additional common pantry ingredients if needed (salt, pepper, oil, etc.).

Respond ONLY with valid JSON in this exact format:
{{
    "name": "Recipe Name",
    "description": "A brief, appetizing description of the dish (1-2 sentences)",
    "servings": 4,
    "prep_time": "15 minutes",
    "cook_time": "30 minutes",
    "total_time": "45 minutes",
    "difficulty": "easy|medium|hard",
    "ingredients": [
        {{"item": "ingredient name", "amount": "1", "unit": "cup", "notes": "optional preparation notes"}}
    ],
    "instructions": [
        "Detailed step 1...",
        "Detailed step 2..."
    ],
    "nutrition": {{
        "calories": "350 kcal",
        "protein": "25g",
        "carbs": "30g",
        "fat": "15g"
    }},
    "tips": [
        "Helpful cooking tip 1",
        "Storage or serving suggestion"
    ],
    "tags": ["quick", "healthy", "comfort-food"]
}}"""

    def _call_openai(self, prompt: str) -> str:
        """
        Make the API call to OpenAI.

        Raises:
            RecipeGenerationError: If the API call fails
        """
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a professional chef with expertise in various cuisines. "
                            "You create detailed, accurate, and delicious recipes. "
                            "You always respond with valid JSON only, no additional text or markdown."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1500
            )

            content = response.choices[0].message.content
            if content is None:
                raise RecipeGenerationError(
                    "The AI returned an empty response. Please try again.",
                    error_type="empty_response"
                )
            return content

        except AuthenticationError as e:
            logger.error(f"OpenAI authentication error: {e}")
            raise RecipeGenerationError(
                "Invalid API key. Please check your OpenAI API key configuration.",
                error_type="authentication_error"
            ) from e

        except RateLimitError as e:
            logger.warning(f"OpenAI rate limit exceeded: {e}")
            # Try to extract retry-after from headers if available
            retry_after = getattr(e, 'retry_after', 60)
            raise RecipeGenerationError(
                "Rate limit exceeded. Please try again later.",
                error_type="rate_limit",
                retry_after=retry_after
            ) from e

        except APIConnectionError as e:
            logger.error(f"OpenAI connection error: {e}")
            raise RecipeGenerationError(
                "Unable to connect to the AI service. Please check your internet connection and try again.",
                error_type="connection_error"
            ) from e

        except APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise RecipeGenerationError(
                "The AI service is temporarily unavailable. Please try again later.",
                error_type="api_error"
            ) from e

    def _parse_response(self, response_text: str) -> dict:
        """
        Parse the OpenAI response into a recipe dictionary.

        Raises:
            RecipeGenerationError: If the response cannot be parsed
        """
        # Clean up response if it contains markdown code blocks
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            # Remove markdown code block markers
            lines = cleaned.split("\n")
            # Remove first line (```json or ```) and last line (```)
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines)

        try:
            recipe = json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse recipe response: {e}")
            logger.debug(f"Response text: {response_text}")
            raise RecipeGenerationError(
                "Failed to parse the generated recipe. Please try again.",
                error_type="parse_error"
            ) from e

        # Validate required fields
        required_fields = ["name", "ingredients", "instructions"]
        missing_fields = [field for field in required_fields if field not in recipe]
        if missing_fields:
            logger.error(f"Recipe missing required fields: {missing_fields}")
            raise RecipeGenerationError(
                f"Generated recipe is incomplete (missing: {', '.join(missing_fields)}). Please try again.",
                error_type="incomplete_recipe"
            )

        return recipe
