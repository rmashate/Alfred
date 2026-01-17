"""
Input Validation Module

Provides validation functions for API request data.
"""

from typing import Tuple, Optional

# Supported values for validation
SUPPORTED_CUISINES = [
    "american", "asian", "chinese", "french", "indian", "italian",
    "japanese", "korean", "mediterranean", "mexican", "thai", "any"
]

SUPPORTED_DIETARY = [
    "none", "vegetarian", "vegan", "gluten-free", "dairy-free",
    "keto", "low-carb", "paleo", "nut-free"
]

# Validation constraints
MIN_INGREDIENTS = 1
MAX_INGREDIENTS = 20
MAX_INGREDIENT_LENGTH = 50


class ValidationError(Exception):
    """Custom exception for validation errors."""

    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


def validate_recipe_request(data: dict) -> Tuple[list, dict]:
    """
    Validate the recipe generation request data.

    Args:
        data: Request JSON data

    Returns:
        Tuple of (ingredients list, preferences dict)

    Raises:
        ValidationError: If validation fails
    """
    if data is None:
        raise ValidationError("Request body must be valid JSON")

    # Validate ingredients
    ingredients = validate_ingredients(data.get("ingredients"))

    # Validate preferences
    preferences = validate_preferences(data.get("preferences", {}))

    return ingredients, preferences


def validate_ingredients(ingredients) -> list:
    """
    Validate the ingredients list.

    Args:
        ingredients: The ingredients value from request

    Returns:
        Validated list of ingredients

    Raises:
        ValidationError: If validation fails
    """
    if ingredients is None:
        raise ValidationError("'ingredients' field is required", field="ingredients")

    if not isinstance(ingredients, list):
        raise ValidationError("'ingredients' must be a list", field="ingredients")

    if len(ingredients) < MIN_INGREDIENTS:
        raise ValidationError(
            f"At least {MIN_INGREDIENTS} ingredient is required",
            field="ingredients"
        )

    if len(ingredients) > MAX_INGREDIENTS:
        raise ValidationError(
            f"Maximum {MAX_INGREDIENTS} ingredients allowed",
            field="ingredients"
        )

    validated_ingredients = []
    for i, ingredient in enumerate(ingredients):
        if not isinstance(ingredient, str):
            raise ValidationError(
                f"Ingredient at index {i} must be a string",
                field="ingredients"
            )

        ingredient = ingredient.strip()

        if not ingredient:
            raise ValidationError(
                f"Ingredient at index {i} cannot be empty",
                field="ingredients"
            )

        if len(ingredient) > MAX_INGREDIENT_LENGTH:
            raise ValidationError(
                f"Ingredient '{ingredient[:20]}...' exceeds maximum length of {MAX_INGREDIENT_LENGTH}",
                field="ingredients"
            )

        # Basic sanitization - remove any potentially harmful characters
        if not ingredient.replace(" ", "").replace("-", "").replace("'", "").isalnum():
            # Allow basic punctuation but check for suspicious patterns
            suspicious_chars = ['<', '>', '{', '}', '[', ']', '\\', '|', ';']
            if any(char in ingredient for char in suspicious_chars):
                raise ValidationError(
                    f"Ingredient '{ingredient}' contains invalid characters",
                    field="ingredients"
                )

        validated_ingredients.append(ingredient.lower())

    return validated_ingredients


def validate_preferences(preferences) -> dict:
    """
    Validate the preferences dictionary.

    Args:
        preferences: The preferences value from request

    Returns:
        Validated preferences dictionary

    Raises:
        ValidationError: If validation fails
    """
    if preferences is None:
        return {}

    if not isinstance(preferences, dict):
        raise ValidationError("'preferences' must be an object", field="preferences")

    validated = {}

    # Validate cuisine
    cuisine = preferences.get("cuisine")
    if cuisine is not None:
        if not isinstance(cuisine, str):
            raise ValidationError("'cuisine' must be a string", field="preferences.cuisine")

        cuisine = cuisine.strip().lower()
        if cuisine and cuisine not in SUPPORTED_CUISINES:
            raise ValidationError(
                f"Unsupported cuisine '{cuisine}'. Supported: {', '.join(SUPPORTED_CUISINES)}",
                field="preferences.cuisine"
            )
        validated["cuisine"] = cuisine if cuisine else "any"

    # Validate dietary
    dietary = preferences.get("dietary")
    if dietary is not None:
        if not isinstance(dietary, str):
            raise ValidationError("'dietary' must be a string", field="preferences.dietary")

        dietary = dietary.strip().lower()
        if dietary and dietary not in SUPPORTED_DIETARY:
            raise ValidationError(
                f"Unsupported dietary restriction '{dietary}'. Supported: {', '.join(SUPPORTED_DIETARY)}",
                field="preferences.dietary"
            )
        validated["dietary"] = dietary if dietary else "none"

    return validated
