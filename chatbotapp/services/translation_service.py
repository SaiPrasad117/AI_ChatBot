# chatbotapp/services/translation_service.py

# Detect language
from langdetect import detect

# Translate text
from deep_translator import GoogleTranslator


def detect_language(text):
    # Detect language from text
    try:
        return detect(text)
    except Exception:
        return "en"


def translate_text(text, target_language):
    # Return empty text as it is
    if not text or not text.strip():
        return text

    # If no target language, return original
    if not target_language:
        return text

    # If target is English, return original
    if target_language == "en":
        return text

    try:
        # Create translator
        translator = GoogleTranslator(
            source="auto",
            target=target_language
        )

        # Translate text
        translated = translator.translate(text)

        # Return translated if available
        if translated:
            return translated

        # Fallback original text
        return text

    except Exception as e:
        # Print error in terminal for debugging
        print("Translation Error:", e)

        # Return original text if translation fails
        return text


def translate_product_listing(analysis_text, target_language):
    # Translate image analysis text also
    return translate_text(analysis_text, target_language)