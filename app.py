from flask import Flask, request, jsonify
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))


@app.route('/api/recipes/generate', methods=['POST'])
def generate_recipe():
    """
    Generate a recipe based on available ingredients and preferences.

    Expected JSON payload:
    {
        "ingredients": ["chicken", "rice", "broccoli"],
        "preferences": {
            "cuisine": "Asian",
            "dietary": "low-carb"
        }
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'No data provided'}), 400

        ingredients = data.get('ingredients', [])
        preferences = data.get('preferences', {})

        if not ingredients:
            return jsonify({'error': 'Ingredients list is required'}), 400

        # Build the prompt for OpenAI
        prompt = f"""Generate a detailed recipe using the following ingredients: {', '.join(ingredients)}.

Preferences:
- Cuisine: {preferences.get('cuisine', 'Any')}
- Dietary restrictions: {preferences.get('dietary', 'None')}

Please provide:
1. Recipe name
2. Description
3. List of all ingredients with quantities
4. Step-by-step cooking instructions
5. Estimated cooking time
6. Serving size

Format the response as a structured recipe."""

        # Call OpenAI API
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a professional chef and recipe creator. Provide detailed, easy-to-follow recipes."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )

        recipe_text = response.choices[0].message.content

        return jsonify({
            'success': True,
            'recipe': recipe_text,
            'ingredients_used': ingredients,
            'preferences': preferences
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'Alfred Recipe Generator'}), 200


@app.route('/', methods=['GET'])
def home():
    """Home endpoint with API information."""
    return jsonify({
        'service': 'Alfred - Recipe Generation Service',
        'version': '1.0.0',
        'endpoints': {
            'generate_recipe': '/api/recipes/generate (POST)',
            'health': '/health (GET)'
        }
    }), 200


if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_ENV') == 'development', host='0.0.0.0', port=5000)
