# E_chat09 → E_chat10 Upgrade Notes
## Vanaspati Spirit Guide — Structured Upgrade

---

## What changed and why

### 1. `chatbotapp/services/client.py`  *(NEW)*
Single shared Groq client — replaces four separate `Groq(api_key=...)` calls
across groq_service, agent_service, product_ai_service, and translation_service.
Import `from .client import get_client` wherever Groq is needed.

---

### 2. `chatbotapp/models.py`
**Product** — two new fields:
  - `stock = PositiveIntegerField(default=0)` — unit count for inventory tracking
  - `is_available = BooleanField(default=True)` — soft on/off switch per product

**ChatMessage** — one new field:
  - `session_id = CharField(max_length=64, db_index=True)` — scopes history to
    one browser session so multiple concurrent users are fully isolated

After deploying, run:
  python manage.py migrate

---

### 3. `chatbotapp/migrations/0002_add_stock_and_session.py`  *(NEW)*
Adds all three new columns. Safe to run on an existing database — all fields
have defaults so no existing rows are broken.

---

### 4. `chatbotapp/services/groq_service.py`  *(full rewrite)*
- Uses the complete Vanaspati Spirit Guide system prompt (cultural expertise,
  anti-hallucination rules, confidence labeling, intent routing)
- Upgraded model: `llama-3.3-70b-versatile` (was llama-3.1-8b-instant)
- `ask_groq()` now accepts `session_id` and builds a conversation history from
  the last 8 ChatMessage rows — the model has full context of past turns
- Image analysis saved to history automatically, so "is this available?" works
  as a follow-up without re-uploading
- `FOLLOW_UP:` line is parsed out and returned as `follow_ups: list[str]` so the
  frontend can render them as clickable chips

---

### 5. `chatbotapp/services/agent_service.py`  *(improved)*
Intent detection now checks in the correct order (most-specific first):
  order_tracking → delivery → payment → recommendation → knowledge → product_search → image_analysis → general

Crafts like "buy sohrai painting" now correctly resolve to `product_search`,
not `knowledge`. Occasion keywords (gift, festival, wedding, diwali, puja)
now route to `recommendation`.

Groq import removed — intent detection is pure Python.

---

### 6. `chatbotapp/services/recommendation_service.py`  *(upgraded)*
- All queries now filter on `is_available=True, stock__gt=0`
- Results ordered by `stock` descending so most-available items surface first
- `products_to_context()` includes stock and availability text so the LLM can
  accurately state "in stock (12 units)" or "currently out of stock"
- Occasion-to-category mapping: gift → Painting/Jewelry/Metal Craft/Textile,
  festival → Painting/Eco Product/Jewelry, wedding → Jewelry/Textile/Painting, etc.

---

### 7. `chatbotapp/services/product_ai_service.py`  *(shared client)*
- Now imports `get_client()` instead of creating its own Groq instance
- Text listing generation upgraded to `llama-3.3-70b-versatile`
- Image analysis fallback chain unchanged

---

### 8. `chatbotapp/services/speech_service.py`  *(cleaned up)*
- Removed unused Groq import
- TTS failure now returns empty string instead of raising — the view layer
  handles it gracefully and omits audio rather than returning a 500 error

---

### 9. `chatbotapp/services/translation_service.py`  *(cleaned up)*
- Removed unused Groq import
- No logic changes

---

### 10. `chatbotapp/views.py`  *(full upgrade)*
- All views now read `session_id` from the request and pass it to services
- `chat_api` returns `follow_ups: list[str]` alongside the existing fields
- Image analysis result is saved as a `ChatMessage(chat_type="image")` entry
  so the chat history includes it for future context resolution
- Every service call is wrapped in try/except — Groq or gTTS outages return
  a user-friendly JSON error instead of an unhandled 500

---

### 11. `chatbotapp/templates/chatbotapp/home.html`  *(4 targeted patches)*

**CSS (after .listing-tag):** `.follow-up-chips` and `.follow-up-chip` styles
  matching the existing amber/ember tribal color palette.

**JS — `getSessionId()` (new, top of script block):**
  Generates a UUID-like session identifier stored in localStorage.
  Persists across page reloads; cleared on `localStorage.clear()`.

**JS — `addFollowUps(questions)` (new, top of script block):**
  Renders a row of clickable chips below bot responses. Clicking a chip
  dismisses the chip tray and sends the question as a new user turn.

**`sendMessageToBackend`:** adds `session_id: getSessionId()` to fetch body,
  calls `addFollowUps(data.follow_ups || [])` after displaying the answer.

**`sendImageToBackend`:** adds `session_id: getSessionId()` to fetch body,
  renders three fixed follow-up chips after image analysis.

---

### 12. `requirements.txt`  *(deduplicated)*
Removed duplicate entries. No version changes.

---

## First-run checklist

1. Rotate your Groq API key at https://console.groq.com/keys (the old key was
   included in the E_chat09.zip you shared externally).
2. Update GROQ_API_KEY in your .env with the new key.
3. `python manage.py migrate`
4. `python manage.py runserver`
5. Open the app and click the sample products button to seed stock data.

