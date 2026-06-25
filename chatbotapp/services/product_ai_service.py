# chatbotapp/services/product_ai_service.py

# Import shared Groq client
from .client import get_client


def generate_product_listing(raw_product_text):
    # Get Groq client
    client = get_client()

    # Prompt for AI product listing
    prompt = f"""
Create an e-commerce product listing for a Jharkhand tribal product.

Raw product details:
{raw_product_text}

Return in this exact format:
Title:
Category:
Short Description:
Cultural Story:
Tags:
"""

    # Call Groq
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You create clear e-commerce listings for Jharkhand tribal products."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.4,
        max_tokens=700,
    )

    # Return generated listing
    return response.choices[0].message.content


def analyze_product_image(image_base64, image_mime="image/jpeg"):
    # Get Groq client
    client = get_client()

    # Vision prompt
    prompt = """
Analyze this product image for Jharcraft Global Mart.

Create a professional product listing.

Use this exact format:

Product Name:
Product Description:
Product Category:
Product Features:
SEO Content:
Social Media Marketing Content:

Rules:
Write plain text only.
Do not use markdown.
Do not use stars, bullets, or hashtags.
If you are not sure about the product, say it appears to be and avoid false certainty.
Focus on Jharkhand tribal crafts, handmade products, handloom, and artisan products.
"""

    # Vision model fallback list
    models = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "llama-3.2-11b-vision-preview",
        "llama-3.2-90b-vision-preview",
    ]

    # Try each vision model
    last_error = None

    for model in models:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{image_mime};base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.3,
                max_tokens=700,
            )

            return response.choices[0].message.content

        except Exception as e:
            last_error = e
            continue

    # If all models fail
    raise last_error