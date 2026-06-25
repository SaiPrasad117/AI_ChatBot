# chatbotapp/services/recommendation_service.py

# Q is used for OR queries
from django.db.models import Q

# Import Product model
from chatbotapp.models import Product

# Fixed catalog: approved products, fixed prices, fuzzy aliases (Rules 1,2,6,7)
from . import catalog


def available_filter():
    # Product should be available and stock must be greater than 0
    return Q(is_available=True, stock__gt=0)


def search_products(message, limit=5):
    # Convert message to lowercase
    text = message.lower()

    # Rule 6: try fuzzy/misspelling match against approved products first.
    matched_names = catalog.match_all_products(text)

    if matched_names:
        return list(
            Product.objects
            .filter(available_filter(), name__in=matched_names)
            .order_by("-stock", "-created_at")[:limit]
        )

    # Fallback keyword search, restricted to the approved catalog only.
    keywords = [
        "sohrai", "khovar", "dokra", "lac", "bangle", "bangles",
        "bamboo", "tasar", "silk", "saree",
        "painting", "craft", "metal", "brass", "horse", "basket",
    ]

    # Build OR query
    query = Q()

    # Search using known keywords first
    for keyword in keywords:
        if keyword in text:
            query |= Q(name__icontains=keyword)
            query |= Q(category__icontains=keyword)
            query |= Q(tags__icontains=keyword)
            query |= Q(description__icontains=keyword)

    # Return products if query exists
    if query:
        return list(
            Product.objects
            .filter(available_filter(), query)
            .distinct()
            .order_by("-stock", "-created_at")[:limit]
        )

    # No match
    return []


def recommend_products(category=None, limit=5):
    # Start with available products
    products = Product.objects.filter(
        available_filter()
    ).order_by("-stock", "-created_at")

    # Filter by category if provided
    if category:
        products = products.filter(category__icontains=category)

    products = list(products[:limit])

    # Rule 7: always present approved products in the fixed catalog order.
    order = catalog.approved_names()
    products.sort(
        key=lambda p: order.index(p.name) if p.name in order else len(order)
    )

    return products


def products_to_context(products):
    # If no products found, return empty context
    if not products:
        return ""

    # Rule 7: enforce fixed catalog order regardless of input order.
    order = catalog.approved_names()
    products = sorted(
        products,
        key=lambda p: order.index(p.name) if p.name in order else len(order),
    )

    # Build product context for Groq
    context = "Verified product catalog data (fixed prices, do not alter):\n"

    # Add each product clearly
    for product in products:
        # Rule 2: price always comes from the fixed catalog, never the DB
        # field, so it can never drift.
        fixed_price = catalog.get_fixed_price(product.name)

        if fixed_price is None:
            # Not one of the six approved products - skip it entirely.
            continue

        availability = "Available" if product.is_available and product.stock > 0 else "Not available"

        context += f"""
Product Name: {product.name}
Price (fixed): ₹{fixed_price}
Availability: {availability}
Description: {product.description}
Cultural Story: {product.cultural_story}
---
"""

    # Return context
    return context