"""Unit tests for input validation."""

import pytest
from validators import (
    validate_recipe_request,
    validate_ingredients,
    validate_preferences,
    ValidationError,
    SUPPORTED_CUISINES,
    SUPPORTED_DIETARY
)


class TestValidateIngredients:
    """Tests for ingredient validation."""

    def test_valid_ingredients(self):
        """Test valid ingredients list."""
        result = validate_ingredients(["chicken", "rice", "broccoli"])
        assert result == ["chicken", "rice", "broccoli"]

    def test_single_ingredient(self):
        """Test single ingredient is valid."""
        result = validate_ingredients(["pasta"])
        assert result == ["pasta"]

    def test_ingredients_normalized_to_lowercase(self):
        """Test ingredients are normalized to lowercase."""
        result = validate_ingredients(["Chicken", "RICE", "Broccoli"])
        assert result == ["chicken", "rice", "broccoli"]

    def test_ingredients_trimmed(self):
        """Test ingredients are trimmed of whitespace."""
        result = validate_ingredients(["  chicken  ", "rice  ", "  broccoli"])
        assert result == ["chicken", "rice", "broccoli"]

    def test_missing_ingredients_raises_error(self):
        """Test that missing ingredients raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients(None)
        assert exc_info.value.field == "ingredients"
        assert "required" in exc_info.value.message.lower()

    def test_empty_ingredients_list_raises_error(self):
        """Test that empty ingredients list raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients([])
        assert exc_info.value.field == "ingredients"
        assert "at least" in exc_info.value.message.lower()

    def test_ingredients_not_list_raises_error(self):
        """Test that non-list ingredients raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients("chicken")
        assert exc_info.value.field == "ingredients"
        assert "must be a list" in exc_info.value.message.lower()

    def test_non_string_ingredient_raises_error(self):
        """Test that non-string ingredient raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients(["chicken", 123, "rice"])
        assert exc_info.value.field == "ingredients"
        assert "must be a string" in exc_info.value.message.lower()

    def test_empty_string_ingredient_raises_error(self):
        """Test that empty string ingredient raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients(["chicken", "", "rice"])
        assert exc_info.value.field == "ingredients"
        assert "cannot be empty" in exc_info.value.message.lower()

    def test_too_many_ingredients_raises_error(self):
        """Test that too many ingredients raises ValidationError."""
        ingredients = [f"ingredient{i}" for i in range(25)]
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients(ingredients)
        assert exc_info.value.field == "ingredients"
        assert "maximum" in exc_info.value.message.lower()

    def test_ingredient_too_long_raises_error(self):
        """Test that overly long ingredient raises ValidationError."""
        long_ingredient = "a" * 60
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients([long_ingredient])
        assert exc_info.value.field == "ingredients"
        assert "exceeds maximum length" in exc_info.value.message.lower()

    def test_ingredient_with_suspicious_chars_raises_error(self):
        """Test that suspicious characters raise ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_ingredients(["chicken<script>"])
        assert exc_info.value.field == "ingredients"
        assert "invalid characters" in exc_info.value.message.lower()

    def test_ingredient_with_hyphen_allowed(self):
        """Test that hyphens are allowed in ingredients."""
        result = validate_ingredients(["sun-dried tomatoes"])
        assert result == ["sun-dried tomatoes"]

    def test_ingredient_with_apostrophe_allowed(self):
        """Test that apostrophes are allowed in ingredients."""
        result = validate_ingredients(["shepherd's pie mix"])
        assert result == ["shepherd's pie mix"]


class TestValidatePreferences:
    """Tests for preferences validation."""

    def test_valid_preferences(self):
        """Test valid preferences."""
        result = validate_preferences({"cuisine": "italian", "dietary": "vegetarian"})
        assert result == {"cuisine": "italian", "dietary": "vegetarian"}

    def test_empty_preferences(self):
        """Test empty preferences returns empty dict."""
        result = validate_preferences({})
        assert result == {}

    def test_none_preferences(self):
        """Test None preferences returns empty dict."""
        result = validate_preferences(None)
        assert result == {}

    def test_cuisine_normalized_to_lowercase(self):
        """Test cuisine is normalized to lowercase."""
        result = validate_preferences({"cuisine": "ITALIAN"})
        assert result["cuisine"] == "italian"

    def test_dietary_normalized_to_lowercase(self):
        """Test dietary is normalized to lowercase."""
        result = validate_preferences({"dietary": "VEGAN"})
        assert result["dietary"] == "vegan"

    def test_preferences_not_dict_raises_error(self):
        """Test that non-dict preferences raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_preferences("italian")
        assert exc_info.value.field == "preferences"

    def test_unsupported_cuisine_raises_error(self):
        """Test that unsupported cuisine raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_preferences({"cuisine": "martian"})
        assert exc_info.value.field == "preferences.cuisine"
        assert "unsupported" in exc_info.value.message.lower()

    def test_unsupported_dietary_raises_error(self):
        """Test that unsupported dietary raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_preferences({"dietary": "breatharian"})
        assert exc_info.value.field == "preferences.dietary"
        assert "unsupported" in exc_info.value.message.lower()

    def test_all_supported_cuisines(self):
        """Test all supported cuisines are accepted."""
        for cuisine in SUPPORTED_CUISINES:
            result = validate_preferences({"cuisine": cuisine})
            assert result["cuisine"] == cuisine

    def test_all_supported_dietary(self):
        """Test all supported dietary options are accepted."""
        for dietary in SUPPORTED_DIETARY:
            result = validate_preferences({"dietary": dietary})
            assert result["dietary"] == dietary


class TestValidateRecipeRequest:
    """Tests for full request validation."""

    def test_valid_full_request(self):
        """Test valid full request."""
        data = {
            "ingredients": ["chicken", "rice"],
            "preferences": {"cuisine": "asian"}
        }
        ingredients, preferences = validate_recipe_request(data)
        assert ingredients == ["chicken", "rice"]
        assert preferences == {"cuisine": "asian"}

    def test_valid_minimal_request(self):
        """Test valid minimal request (ingredients only)."""
        data = {"ingredients": ["pasta"]}
        ingredients, preferences = validate_recipe_request(data)
        assert ingredients == ["pasta"]
        assert preferences == {}

    def test_none_data_raises_error(self):
        """Test that None data raises ValidationError."""
        with pytest.raises(ValidationError) as exc_info:
            validate_recipe_request(None)
        assert "valid JSON" in exc_info.value.message
