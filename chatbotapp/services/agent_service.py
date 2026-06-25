# chatbotapp/services/agent_service.py

def detect_intent(message):
    # Convert message to lowercase
    text = message.lower().strip()

    # Follow-up intent
    if any(k in text for k in [
        "price", "cost", "available", "availability", "stock",
        "tell me more", "more", "details", "story", "culture",
        "cultural", "how to buy", "is it", "this", "that", "its"
    ]):
        return "follow_up"

    # Order tracking intent
    if any(k in text for k in [
        "track", "tracking", "order id", "order number",
        "where is my order", "order status", "my order"
    ]):
        return "order_tracking"

    # Delivery intent
    if any(k in text for k in [
        "delivery", "shipping", "arrive", "dispatch", "when will"
    ]):
        return "delivery"

    # Payment intent
    if any(k in text for k in [
        "payment", "upi", "refund", "return", "cancel", "invoice", "pay"
    ]):
        return "payment"

    # Recommendation intent
    if any(k in text for k in [
        "recommend", "suggest", "gift", "best", "similar", "popular",
        "festival", "wedding", "birthday"
    ]):
        return "recommendation"

    # Customer support intent
    if any(k in text for k in [
        "support", "customer care", "help", "complaint", "contact"
    ]):
        return "customer_care"

    # Product/craft intent
    if any(k in text for k in [
        "product", "products", "show", "list", "buy",
        "sohrai", "khovar", "dokra", "lac", "tasar", "bamboo",
        "sal leaf", "painting", "craft", "saree", "jewelry"
    ]):
        return "product_search"

    # Default general intent
    return "general"