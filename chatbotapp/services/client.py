# chatbotapp/services/client.py

# Import Groq SDK client
from groq import Groq

# Import Django settings to read GROQ_API_KEY
from django.conf import settings


# Store one reusable Groq client
_client = None


def get_client():
    # Use global client variable
    global _client

    # Create Groq client only once
    if _client is None:
        _client = Groq(api_key=settings.GROQ_API_KEY)

    # Return existing client
    return _client