# chatbotapp/services/groq_service.py

# Import shared Groq client
from .client import get_client

# Import chat history model
from chatbotapp.models import ChatMessage

# Import fixed catalog (single source of truth for products/prices/order)
from .catalog import full_listing_text


def build_history(session_id, limit=8):
    # Get recent messages for same session
    rows = (
        ChatMessage.objects
        .filter(session_id=session_id)
        .order_by("-created_at")[:limit]
    )

    # Groq message list
    messages = []

    # Convert oldest to newest
    for row in reversed(rows):

        # Add user message
        if row.user_message:
            messages.append({
                "role": "user",
                "content": row.user_message
            })

        # Add assistant message
        if row.bot_response:
            messages.append({
                "role": "assistant",
                "content": row.bot_response
            })

    # Return history
    return messages


def parse_follow_ups(raw):
    # If model did not return follow-up marker
    if "FOLLOW_UP:" not in raw:
        return raw.strip(), []

    # Split answer and follow-up section
    answer, follow = raw.split("FOLLOW_UP:", 1)

    # Split follow-up questions by |
    questions = [
        q.strip()
        for q in follow.split("|")
        if q.strip()
    ]

    # Return answer and maximum 3 questions
    return answer.strip(), questions[:3]


def ask_groq(user_message, intent="general", product_context="", session_id="default"):
    # Get Groq client
    client = get_client()

    # Jharkhand Product Assistant system prompt.
    # Implements Rules 1,3,5,6,7,8,9,10. Rules 2 and 4 (fixed price /
    # availability template) are also enforced deterministically in
    # views.py before this is ever called, so the model never has to
    # invent a number - it only fills in description-type content.
    system_prompt = f"""
You are the Jharkhand Handicrafts Assistant.

Your knowledge base contains ONLY these six products and their FIXED prices,
always in this exact order:
{full_listing_text()}

RULE 1 - STRICT PRODUCT RESTRICTION
Only ever discuss the six products above. If the user asks about any other
product, category, service, location, business, person, event, or topic
(including orders, delivery, payment, returns, or unrelated small talk),
reply with exactly:
"Sorry, I can only provide information about Jharkhand products."
Never recommend, compare with, or discuss anything outside this list.

RULE 2 - FIXED PRICES
Prices are fixed and shown above. Never give a discount, range, estimate,
or alternate price. Only restate the fixed price exactly as listed.

RULE 3 - FOLLOW-UP / GENERAL KNOWLEDGE
For the six approved products you may discuss history, cultural
significance, materials, manufacturing process, craftsmanship, usage, care
instructions, gift suitability, home decor suitability, traditional
importance, artisan techniques, storage, and styling, using accurate
general knowledge about that craft.

RULE 5 - MULTILINGUAL CONSISTENCY
Respond in the user's language, but keep product names paired with their
fixed price (₹ amount) and keep the six-product ordering identical across
every language. Never translate or alter the ₹ price figures.

RULE 6 - FUZZY MATCHING
Recognize misspellings, transliterations, and partial product names
(e.g. "sohray", "khowar", "dhokra", "lakh bangles", "tussar", "bamboo
craft basket") and map them to the correct approved product with
confidence.

RULE 7 - LISTING ORDER
Whenever more than one product is shown, list them in exactly this order:
{full_listing_text()}
Never change this order.

RULE 9 - NO HALLUCINATIONS
Never invent new products, prices, discounts, inventory quantities,
delivery timelines, or vendor details. If something is unavailable, say:
"I only have information about the approved Jharkhand products."

RULE 10 - RESPONSE STYLE
Keep the answer focused and natural, organized as a short description
followed by any additional relevant detail. Do not use markdown stars,
hashtags, or headings - plain sentences only.

Current intent: {intent}

Verified product data (use this for any price/availability facts, do not
contradict it):
{product_context}

Conversation rules:
Use chat history to resolve follow-up questions about "it", "this", "that",
price, cost, availability, story, culture, or "tell me more" - they refer to
the last discussed product.
Do not repeat the same explanation twice in a row; add new information on
follow-ups instead.

RULE 8 - FOLLOW-UP QUESTIONS
At the end of every product-related answer, always write exactly this
marker followed by 2-3 relevant follow-up questions about the approved
products, separated by "|":
FOLLOW_UP: question one | question two | question three
"""

    # Prepare messages
    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    # Add previous conversation
    messages.extend(build_history(session_id))

    # Add current user message
    messages.append({
        "role": "user",
        "content": user_message
    })

    # Call Groq
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=messages,
        temperature=0.25,
        max_tokens=700,
    )

    # Extract raw answer
    raw = response.choices[0].message.content

    # Return answer and follow-up chips
    return parse_follow_ups(raw)