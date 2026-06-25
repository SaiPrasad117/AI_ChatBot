# chatbotapp/services/catalog.py
#
# Single source of truth for the Jharkhand Product Assistant.
# Implements:
#   Rule 1  - Strict product restriction (only these 6 items exist)
#   Rule 2  - Fixed prices (never change, never come from elsewhere)
#   Rule 6  - Fuzzy matching / misspelling / transliteration recognition
#   Rule 7  - Fixed display order, never changes

# Approved products in required display order. This list IS the catalog.
# No other product, price, or order is valid anywhere in the app.
APPROVED_PRODUCTS = [
    {"name": "Sohrai Painting", "price": 1200},
    {"name": "Khovar Painting", "price": 1500},
    {"name": "Dokra Horse", "price": 2500},
    {"name": "Lac Bangles", "price": 350},
    {"name": "Tasar Silk Saree", "price": 4500},
    {"name": "Bamboo Basket", "price": 600},
]

# Misspellings / transliterations / partial names -> canonical product name.
# Keys are canonical names (lowercase), values are alias substrings to match.
PRODUCT_ALIASES = {
    "sohrai painting": [
        "sohrai", "sohray", "soharai", "sohrai art", "sohry painting", "sohrai paint",
    ],
    "khovar painting": [
        "khovar", "khowar", "kovar", "khover", "khovar paint", "khovar art",
    ],
    "dokra horse": [
        "dokra horse", "dhokra horse", "dokhra", "dhokra", "dokra",
    ],
    "lac bangles": [
        "lac bangle", "lac bangles", "lakh bangles", "lac bracelet", "lac",
    ],
    "tasar silk saree": [
        "tasar silk saree", "tasar silk", "tasar saree", "tasar", "tussar", "taser silk",
    ],
    "bamboo basket": [
        "bamboo storage basket", "bamboo craft basket", "bamboo basket", "bamboo",
    ],
}

# Canonical lookup (lowercase name -> proper-cased name + fixed price).
_BY_LOWER_NAME = {p["name"].lower(): p for p in APPROVED_PRODUCTS}


def approved_names():
    """Return approved product names in fixed display order."""
    return [p["name"] for p in APPROVED_PRODUCTS]


def get_fixed_price(product_name):
    """Rule 2: Return the fixed price for an approved product, else None."""
    entry = _BY_LOWER_NAME.get((product_name or "").strip().lower())
    return entry["price"] if entry else None


def is_approved_product(product_name):
    return (product_name or "").strip().lower() in _BY_LOWER_NAME


def match_product(text):
    """
    Rule 6: Fuzzy-match free text against known aliases/misspellings.
    Returns the canonical, properly-cased product name, or None if no
    confident match was found.
    """
    if not text:
        return None

    lower = text.lower()

    # Check longer/more specific aliases first to avoid weak partial hits
    # (e.g. "dokra horse" should win over a bare "dokra").
    scored = []
    for canonical, aliases in PRODUCT_ALIASES.items():
        for alias in aliases:
            if alias in lower:
                scored.append((len(alias), canonical))

    if not scored:
        return None

    scored.sort(reverse=True)  # longest alias match wins
    best_canonical = scored[0][1]
    return _BY_LOWER_NAME[best_canonical]["name"]


def match_all_products(text):
    """Return every approved product canonical name mentioned/matched in text."""
    if not text:
        return []

    lower = text.lower()
    found = []

    for canonical, aliases in PRODUCT_ALIASES.items():
        if any(alias in lower for alias in aliases):
            name = _BY_LOWER_NAME[canonical]["name"]
            if name not in found:
                found.append(name)

    # Keep Rule 7 fixed order regardless of match order.
    found.sort(key=lambda n: approved_names().index(n))
    return found


def availability_response(product_name):
    """
    Rule 4: Exact availability response template.
    Never invents stock numbers - only the fixed product + price.
    """
    price = get_fixed_price(product_name)
    if price is None:
        return "I only have information about the approved Jharkhand products."

    return (
        "Availability may vary depending on inventory. The product details are:\n\n"
        f"{product_name} – ₹{price}"
    )


def price_response(product_name):
    """Rule 2: Plain fixed-price answer for a single approved product."""
    price = get_fixed_price(product_name)
    if price is None:
        return "I only have information about the approved Jharkhand products."

    return f"{product_name} – ₹{price}"


def full_listing_text():
    """Rule 7: Full catalog, always in this exact fixed order."""
    lines = [
        f"{i}. {p['name']} – ₹{p['price']}"
        for i, p in enumerate(APPROVED_PRODUCTS, start=1)
    ]
    return "\n".join(lines)
