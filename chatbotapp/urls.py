# urls.py  —  chatbotapp
# CHANGE: added /api/image-analyze/ route for camera feature

from django.urls import path
from .views import (
    home,
    chat_api,
    image_analyze,          # NEW — camera / photo product identification
    ai_product_listing,
    add_sample_products,
    product_list,
    chat_history,
)

urlpatterns = [
    # E-commerce page with floating chatbot
    path("", home, name="home"),

    # Text / voice chatbot API
    path("api/chat/", chat_api, name="chat_api"),

    # NEW: Camera image analysis API
    # Receives base64 image → Groq vision → returns full product listing
    path("api/image-analyze/", image_analyze, name="image_analyze"),

    # AI product listing from raw text
    path("api/ai-product-listing/", ai_product_listing, name="ai_product_listing"),

    # Seed sample products
    path("api/add-sample-products/", add_sample_products, name="add_sample_products"),

    # Product list
    path("api/products/", product_list, name="product_list"),

    # Chat history
    path("api/history/", chat_history, name="chat_history"),
]