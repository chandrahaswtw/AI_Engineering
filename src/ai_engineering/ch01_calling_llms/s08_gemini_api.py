import os
from google import genai

# Using google AI SDK  - uv add google-genai


def use_google_ai_sdk():

    # This automatically looks for env variable. For openAI - GEMINI_API_KEY

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client()

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents="Describe the color Blue to someone who's never been able to see in 1 sentence",
    )
    return response.text
