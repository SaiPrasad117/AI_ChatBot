# chatbotapp/services/speech_service.py

# Converts binary audio to base64 text
import base64

# Regex for cleaning text
import re

# In-memory audio buffer
from io import BytesIO

# Google Text To Speech
from gtts import gTTS


def clean_text_for_speech(text):
    # Return empty text directly
    if not text:
        return text

    # Remove markdown links
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # Remove markdown stars
    text = re.sub(r"\*{1,3}", "", text)

    # Replace underscores
    text = re.sub(r"_{1,3}", " ", text)

    # Remove backticks
    text = text.replace("`", "")

    # Remove headings
    text = re.sub(r"^\s*#+\s*", "", text, flags=re.MULTILINE)

    # Remove hashtags
    text = re.sub(r"#\S+", "", text)
    text = text.replace("#", "")

    # Remove bullets
    text = re.sub(r"^\s*[-*]\s+", "", text, flags=re.MULTILINE)

    # Remove numbered lists
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)

    # Convert ₹ symbol into rupees
    text = text.replace("₹", " rupees ")

    # Remove comma inside numbers
    text = re.sub(r"(\d),(\d)", r"\1\2", text)

    # Convert colon into natural pause
    text = re.sub(r":\s*", ", ", text)

    # Replace hyphen with space
    text = text.replace("-", " ")

    # Remove apostrophes
    text = re.sub(r"['\u2019\u2018]", "", text)

    # Collapse spaces
    text = re.sub(r"\s+", " ", text).strip()

    # Return clean text
    return text


def text_to_speech_base64(text, language_code):
    # If no text, no audio
    if not text or not text.strip():
        return ""

    # Clean text before speaking
    speech_text = clean_text_for_speech(text)

    # gTTS language fallback map
    supported_languages = {
        "en": "en",
        "hi": "hi",
        "te": "te",
        "ta": "ta",
        "kn": "kn",
        "ml": "ml",
        "mr": "mr",
        "bn": "bn",
    }

    # Pick supported language
    lang = supported_languages.get(language_code, "en")

    try:
        # Create memory buffer
        audio_buffer = BytesIO()

        # Generate speech
        tts = gTTS(
            text=speech_text,
            lang=lang,
            slow=False
        )

        # Write audio into memory
        tts.write_to_fp(audio_buffer)

        # Move pointer to start
        audio_buffer.seek(0)

        # Convert bytes to base64
        return base64.b64encode(
            audio_buffer.read()
        ).decode("utf-8")

    except Exception as e:
        # Print error in terminal
        print("TTS Error:", e)

        # Return empty audio if TTS fails
        return ""