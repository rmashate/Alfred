"""Services package for Alfred Recipe Generator."""

from .recipe_service import RecipeService, RecipeGenerationError

__all__ = ["RecipeService", "RecipeGenerationError"]
