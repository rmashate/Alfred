"""
Alfred - Recipe Generation Service

A Flask web service that generates recipe ideas based on available ingredients
and user preferences using OpenAI's API.
"""

import logging
import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException
from services import RecipeService, RecipeGenerationError
from validators import validate_recipe_request, ValidationError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if os.getenv("FLASK_ENV") == "development" else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize Recipe Service (deferred to handle missing API key gracefully)
recipe_service = None


def get_recipe_service():
    """Get or initialize the recipe service."""
    global recipe_service
    if recipe_service is None:
        recipe_service = RecipeService()
    return recipe_service


@app.route("/api/recipes/generate", methods=["POST"])
def generate_recipe():
    """
    Generate a recipe based on provided ingredients and preferences.

    Expected JSON body:
    {
        "ingredients": ["ingredient1", "ingredient2", ...],
        "preferences": {
            "cuisine": "optional cuisine type",
            "dietary": "optional dietary restrictions"
        }
    }

    Returns:
        JSON response with generated recipe or error message.
    """
    data = request.get_json()

    # Validate input
    ingredients, preferences = validate_recipe_request(data)

    # Generate recipe
    service = get_recipe_service()
    recipe = service.generate_recipe(ingredients, preferences)

    logger.info(f"Generated recipe: {recipe.get('name', 'Unknown')} for ingredients: {ingredients}")

    return jsonify(recipe)


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "Alfred Recipe Generator"})


# Error Handlers

@app.errorhandler(ValidationError)
def handle_validation_error(error):
    """Handle validation errors."""
    logger.warning(f"Validation error: {error.message}")
    response = {
        "error": "Validation Error",
        "message": error.message
    }
    if error.field:
        response["field"] = error.field
    return jsonify(response), 400


@app.errorhandler(RecipeGenerationError)
def handle_recipe_generation_error(error):
    """Handle recipe generation errors."""
    logger.error(f"Recipe generation error: {error.message} (type: {error.error_type})")

    response = {
        "error": "Recipe Generation Error",
        "error_type": error.error_type,
        "message": error.message
    }

    # Determine appropriate status code based on error type
    status_code = 500
    if error.error_type == "rate_limit":
        status_code = 429
        if error.retry_after:
            response["retry_after"] = error.retry_after
    elif error.error_type == "authentication_error":
        status_code = 503  # Service unavailable due to config issue
    elif error.error_type == "configuration_error":
        status_code = 503
    elif error.error_type in ("connection_error", "api_error"):
        status_code = 502  # Bad gateway

    return jsonify(response), status_code


@app.errorhandler(400)
def handle_bad_request(error):
    """Handle 400 Bad Request errors."""
    return jsonify({
        "error": "Bad Request",
        "message": "The request could not be understood. Please check the request format."
    }), 400


@app.errorhandler(404)
def handle_not_found(error):
    """Handle 404 Not Found errors."""
    return jsonify({
        "error": "Not Found",
        "message": "The requested resource was not found."
    }), 404


@app.errorhandler(405)
def handle_method_not_allowed(error):
    """Handle 405 Method Not Allowed errors."""
    return jsonify({
        "error": "Method Not Allowed",
        "message": f"The {request.method} method is not allowed for this endpoint."
    }), 405


@app.errorhandler(500)
def handle_internal_error(error):
    """Handle 500 Internal Server Error."""
    logger.exception("Internal server error")
    return jsonify({
        "error": "Internal Server Error",
        "message": "An unexpected error occurred. Please try again later."
    }), 500


@app.errorhandler(HTTPException)
def handle_http_exception(error):
    """Handle all other HTTP exceptions."""
    return jsonify({
        "error": error.name,
        "message": error.description
    }), error.code


@app.errorhandler(Exception)
def handle_exception(error):
    """Handle all uncaught exceptions."""
    logger.exception(f"Unhandled exception: {error}")
    return jsonify({
        "error": "Internal Server Error",
        "message": "An unexpected error occurred. Please try again later."
    }), 500


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_ENV") == "development")
