# chatbotapp/views.py

# This file contains all Django views and API endpoints for:
# 1. Home page
# 2. Chatbot text and voice flow
# 3. Camera/image product analysis
# 4. AI product listing
# 5. Sample product loading
# 6. Product list API
# 7. Chat history API

import logging

# render is used to return HTML template.
from django.shortcuts import render

# JsonResponse is used to return JSON response to frontend.
from django.http import JsonResponse

# api_view converts normal Django function into REST API endpoint.
from rest_framework.decorators import api_view

# Import database models.
from .models import Product, ChatMessage

# Converts bot reply into voice/audio base64.
from .services.speech_service import text_to_speech_base64

# Detects user intent.
from .services.agent_service import detect_intent

# Calls Groq LLM.
from .services.groq_service import ask_groq

# Translation helpers.
from .services.translation_service import (
    detect_language,
    translate_text,
    translate_product_listing,
)

# Product listing and image analysis services.
from .services.product_ai_service import (
    generate_product_listing,
    analyze_product_image,
)

# Product search and recommendation helpers.
from .services.recommendation_service import (
    search_products,
    recommend_products,
    products_to_context,
)

# Fixed catalog: approved products, fixed prices, fuzzy aliases (Rules 1,2,6,7)
from .services import catalog


# Logger prints backend errors in terminal.
logger = logging.getLogger(__name__)


# This response is used when user asks outside project scope (Rule 1).
OFF_TOPIC_ANSWER = "Sorry, I can only provide information about Jharkhand products."


# Follow-up suggestions for off-topic messages (kept inside the 6-product scope).
OFF_TOPIC_FOLLOW_UPS = [
    "Show me all Jharkhand products",
    "Tell me about Sohrai Painting",
    "What is the price of Dokra Horse?",
]


# Follow-up suggestions after image analysis.
IMAGE_FOLLOW_UPS = [
    "Is this product available?",
    "Tell me its price",
    "Show similar products",
]


# This opens the ecommerce page with floating chatbot.
def home(request):
    return render(request, "chatbotapp/home.html")


# Translate list of follow-up chips into selected language.
def translate_list(items, target_language):
    translated_items = []

    for item in items:
        try:
            translated_items.append(translate_text(item, target_language))
        except Exception:
            translated_items.append(item)

    return translated_items


# Get last product/topic discussed in this browser session.
def get_last_topic(session_id):
    last_chat = (
        ChatMessage.objects
        .filter(session_id=session_id)
        .exclude(current_topic="")
        .order_by("-created_at")
        .first()
    )

    if last_chat:
        return last_chat.current_topic

    return ""


# Extract product/topic name from text (Rule 6: fuzzy match first).
def extract_topic(text):
    # Try fuzzy/misspelling match against the 6 approved products first.
    matched = catalog.match_product(text)
    if matched:
        return matched.lower()

    # Fallback generic keywords still pointing only at approved products.
    keywords = [
        "sohrai", "khovar", "dokra", "lac", "bamboo", "tasar",
        "painting", "saree", "dokra horse", "lac bangles",
        "tasar silk saree", "bamboo basket",
    ]

    lower_text = text.lower()

    for keyword in keywords:
        if keyword in lower_text:
            return keyword

    return ""


# Detect whether current message is a follow-up question.
def is_follow_up_message(english_message):
    follow_up_words = [
        "price",
        "cost",
        "availability",
        "available",
        "stock",
        "buy",
        "details",
        "tell me more",
        "more",
        "culture",
        "cultural",
        "story",
        "its",
        "this",
        "that",
        "about it",
        "explain",
        "material",
        "size",
        "color",
        "delivery",
        "how to buy",
        "is it",
        "what about",
    ]

    lower_message = english_message.lower()

    return any(word in lower_message for word in follow_up_words)


# Add previous product/topic into short follow-up question.
def apply_followup_context(english_message, previous_topic):
    if not previous_topic:
        return english_message

    if is_follow_up_message(english_message):
        return previous_topic + " " + english_message

    return english_message


# Search product table after applying follow-up topic.
def get_products_for_message(english_message, intent):
    products = search_products(english_message)

    if intent == "recommendation" and not products:
        products = recommend_products()

    if intent == "product_search" and not products:
        products = recommend_products()

    return products


# Build direct, deterministic answer for price/availability questions.
# Rule 2 (fixed price) and Rule 4 (exact availability template) must never
# be left to the LLM, so they are answered straight from the fixed catalog.
def build_direct_product_answer(english_message, products):
    if not products:
        return ""

    lower_message = english_message.lower()

    wants_availability = any(
        word in lower_message
        for word in ["stock", "available", "availability", "in stock"]
    )
    wants_price = any(word in lower_message for word in ["price", "cost", "rate"])

    if not (wants_availability or wants_price):
        return ""

    # Only keep products that are part of the approved 6-item catalog.
    approved = [p for p in products if catalog.is_approved_product(p.name)][:3]

    if not approved:
        return "I only have information about the approved Jharkhand products."

    lines = []

    for product in approved:
        if wants_availability:
            lines.append(catalog.availability_response(product.name))
        else:
            lines.append(catalog.price_response(product.name))

    return "\n\n".join(lines)


# Save chat message with memory topic.
def save_chat_message(
    session_id,
    user_message,
    bot_response,
    language,
    chat_type,
    intent,
    current_topic,
):
    ChatMessage.objects.create(
        session_id=session_id,
        user_message=user_message,
        bot_response=bot_response,
        language=language,
        chat_type=chat_type,
        intent=intent,
        current_topic=current_topic,
    )


# Main chatbot API.
@api_view(["POST"])
def chat_api(request):
    user_message = request.data.get("message", "").strip()
    chat_type = request.data.get("chat_type", "text")
    session_id = request.data.get("session_id", "default")
    target_language = request.data.get("target_language")

    if not user_message:
        return JsonResponse({"error": "Message is required"}, status=400)

    try:
        user_language = detect_language(user_message)
    except Exception:
        user_language = "en"

    final_language = target_language or user_language

    try:
        english_message = translate_text(user_message, "en")
    except Exception:
        english_message = user_message

    previous_topic = get_last_topic(session_id)

    english_message = apply_followup_context(
        english_message=english_message,
        previous_topic=previous_topic,
    )

    intent = detect_intent(english_message)

    # Rule 1: this assistant only ever discusses the 6 approved products.
    # Order tracking, delivery, payment, and general customer-care service
    # topics are outside that scope, so they get the same fixed refusal.
    if intent in ("order_tracking", "delivery", "payment", "customer_care"):
        intent = "off_topic"

    if intent == "off_topic":
        final_answer = translate_text(OFF_TOPIC_ANSWER, final_language)
        follow_ups = translate_list(OFF_TOPIC_FOLLOW_UPS, final_language)

        try:
            audio_base64 = text_to_speech_base64(final_answer, final_language)
        except Exception as exc:
            logger.warning("TTS error: %s", exc)
            audio_base64 = ""

        save_chat_message(
            session_id=session_id,
            user_message=user_message,
            bot_response=OFF_TOPIC_ANSWER,
            language=final_language,
            chat_type=chat_type,
            intent=intent,
            current_topic=previous_topic,
        )

        return JsonResponse({
            "detected_language": user_language,
            "target_language": final_language,
            "intent": intent,
            "user_text": user_message,
            "answer_text": final_answer,
            "follow_ups": follow_ups,
            "audio_base64": audio_base64,
            "audio_format": "audio/mp3",
        })

    product_context = ""
    products = []

    if intent in ["product_search", "recommendation", "knowledge", "follow_up", "general"]:
        products = get_products_for_message(english_message, intent)
        product_context = products_to_context(products)

    direct_answer = build_direct_product_answer(english_message, products)

    if direct_answer:
        english_answer = direct_answer
        english_follow_ups = [
            "Tell me the cultural story",
            "Show me all Jharkhand products",
            "What is it made of?",
        ]
    else:
        try:
            english_answer, english_follow_ups = ask_groq(
                user_message=english_message,
                intent=intent,
                product_context=product_context,
                session_id=session_id,
            )
        except Exception as exc:
            logger.error("Groq error: %s", exc)
            return JsonResponse(
                {"error": "AI assistant is temporarily unavailable. Please try again."},
                status=503,
            )

    try:
        final_answer = translate_text(english_answer, final_language)
    except Exception:
        final_answer = english_answer

    follow_ups = translate_list(english_follow_ups, final_language)

    try:
        audio_base64 = text_to_speech_base64(final_answer, final_language)
    except Exception as exc:
        logger.warning("TTS error: %s", exc)
        audio_base64 = ""

    current_topic = extract_topic(english_message)

    if not current_topic and products:
        current_topic = products[0].name.lower()

    if not current_topic:
        current_topic = previous_topic

    save_chat_message(
        session_id=session_id,
        user_message=user_message,
        bot_response=english_answer,
        language=final_language,
        chat_type=chat_type,
        intent=intent,
        current_topic=current_topic,
    )

    return JsonResponse({
        "detected_language": user_language,
        "target_language": final_language,
        "intent": intent,
        "user_text": user_message,
        "answer_text": final_answer,
        "follow_ups": follow_ups,
        "audio_base64": audio_base64,
        "audio_format": "audio/mp3",
    })


# Image analysis API.
@api_view(["POST"])
def image_analyze(request):
    image_base64 = request.data.get("image_base64", "").strip()
    image_mime = request.data.get("image_mime", "image/jpeg")
    target_language = request.data.get("target_language", "en")
    session_id = request.data.get("session_id", "default")

    if not image_base64:
        return JsonResponse({"error": "image_base64 is required"}, status=400)

    if image_base64.startswith("data:"):
        try:
            image_base64 = image_base64.split(",", 1)[1]
        except IndexError:
            return JsonResponse({"error": "Malformed image data"}, status=400)

    if len(image_base64) > 4_000_000:
        return JsonResponse(
            {"error": "Image is too large. Please use image under 3 MB."},
            status=413,
        )

    try:
        analysis_text = analyze_product_image(image_base64, image_mime)
    except Exception as exc:
        logger.error("Image analysis error: %s", exc)
        return JsonResponse(
            {"error": "Image analysis failed. Please try again."},
            status=503,
        )

    try:
        translated_analysis = translate_product_listing(analysis_text, target_language)
    except Exception:
        translated_analysis = analysis_text

    try:
        audio_base64 = text_to_speech_base64(translated_analysis, target_language)
    except Exception as exc:
        logger.warning("TTS error: %s", exc)
        audio_base64 = ""

    current_topic = extract_topic(analysis_text)

    if not current_topic:
        current_topic = "uploaded product image"

    save_chat_message(
        session_id=session_id,
        user_message="[Camera Image]",
        bot_response=analysis_text,
        language=target_language,
        chat_type="image",
        intent="image_analysis",
        current_topic=current_topic,
    )

    follow_ups = translate_list(IMAGE_FOLLOW_UPS, target_language)

    return JsonResponse({
        "analysis": translated_analysis,
        "answer_text": translated_analysis,
        "follow_ups": follow_ups,
        "audio_base64": audio_base64,
        "audio_format": "audio/mp3",
    })


@api_view(["POST"])
def ai_product_listing(request):
    raw_text = request.data.get("product_details")

    if not raw_text:
        return JsonResponse({"error": "product_details is required"}, status=400)

    listing = generate_product_listing(raw_text)

    return JsonResponse({
        "ai_product_listing": listing
    })


@api_view(["POST"])
def add_sample_products(request):
    sample_products = [
        {
            "name": "Sohrai Painting",
            "category": "Painting",
            "description": "Traditional Jharkhand tribal painting made with natural motifs.",
            "price": 1200,
            "tags": "sohrai, painting, tribal art, jharkhand, wall art",
            "cultural_story": "Sohrai painting is linked with harvest festivals and tribal cultural expression.",
            "stock": 12,
            "is_available": True,
        },
        {
            "name": "Khovar Painting",
            "category": "Painting",
            "description": "Wedding-themed tribal painting tradition of Jharkhand.",
            "price": 1500,
            "tags": "khovar, painting, wedding art, tribal art",
            "cultural_story": "Khovar paintings are traditionally connected with marriage rituals.",
            "stock": 8,
            "is_available": True,
        },
        {
            "name": "Dokra Horse",
            "category": "Metal Craft",
            "description": "Handmade brass Dokra horse using lost-wax casting.",
            "price": 2500,
            "tags": "dokra, metal craft, brass, horse, tribal craft",
            "cultural_story": "Dokra craft is an ancient lost-wax metal casting tradition.",
            "stock": 5,
            "is_available": True,
        },
        {
            "name": "Lac Bangles",
            "category": "Jewelry",
            "description": "Handmade colorful lac bangles made by tribal artisans.",
            "price": 350,
            "tags": "lac, bangles, jewelry, tribal jewelry",
            "cultural_story": "Lac bangles are traditional ornaments worn by tribal women.",
            "stock": 25,
            "is_available": True,
        },
        {
            "name": "Tasar Silk Saree",
            "category": "Textile",
            "description": "Natural Tasar silk saree from Jharkhand.",
            "price": 4500,
            "tags": "tasar, silk, saree, textile, jharkhand",
            "cultural_story": "Tasar silk is one of Jharkhand's important forest-based textile products.",
            "stock": 6,
            "is_available": True,
        },
        {
            "name": "Bamboo Basket",
            "category": "Bamboo Craft",
            "description": "Eco-friendly handmade bamboo basket.",
            "price": 600,
            "tags": "bamboo, basket, eco friendly, craft",
            "cultural_story": "Bamboo craft is widely used in Jharkhand tribal daily life.",
            "stock": 18,
            "is_available": True,
        },
    ]

    for item in sample_products:
        Product.objects.update_or_create(
            name=item["name"],
            defaults=item,
        )

    return JsonResponse({
        "message": "Sample Jharkhand tribal products added or updated successfully"
    })


@api_view(["GET"])
def product_list(request):
    products = Product.objects.all().order_by("-created_at")

    data = []

    for product in products:
        data.append({
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "description": product.description,
            "price": str(product.price),
            "tags": product.tags,
            "cultural_story": product.cultural_story,
            "stock": product.stock,
            "is_available": product.is_available,
        })

    return JsonResponse({"products": data})


@api_view(["GET"])
def chat_history(request):
    session_id = request.GET.get("session_id", "default")

    chats = (
        ChatMessage.objects
        .filter(session_id=session_id)
        .order_by("-created_at")[:50]
    )

    data = []

    for chat in chats:
        data.append({
            "user_message": chat.user_message,
            "bot_response": chat.bot_response,
            "language": chat.language,
            "chat_type": chat.chat_type,
            "intent": chat.intent,
            "current_topic": chat.current_topic,
            "created_at": chat.created_at,
        })

    return JsonResponse({"history": data})