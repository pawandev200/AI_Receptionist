"""
LLM service — Groq (free tier, fast).

Token cap is 80 — forces the model to give one-sentence answers.
Temperature 0.3 — deterministic, professional, no rambling.
"""
import logging
from groq import AsyncGroq
from app.config import settings

logger = logging.getLogger(__name__)

_client = AsyncGroq(api_key=settings.GROQ_API_KEY)

# 80 tokens ≈ 1–2 short sentences. Enough for any voice response.
# Raising this makes the AI verbose — don't.
_MAX_TOKENS = 80
_MAX_HISTORY_TURNS = 6  # last 6 turns = 3 exchanges — sufficient for booking


async def get_response(messages: list[dict], system_prompt: str) -> str:
    capped = messages[-(_MAX_HISTORY_TURNS * 2):]

    full_messages = [
        {"role": "system", "content": system_prompt},
        *capped,
    ]

    try:
        response = await _client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=full_messages,
            max_tokens=_MAX_TOKENS,
            temperature=0.3,
        )
        text = response.choices[0].message.content.strip()

        # Strip any leading filler the model might add
        filler = ["certainly!", "absolutely!", "of course!", "sure!", "great!",
                  "sure,", "of course,", "certainly,", "absolutely,"]
        lower = text.lower()
        for f in filler:
            if lower.startswith(f):
                text = text[len(f):].strip()
                # Capitalise first letter
                text = text[0].upper() + text[1:] if text else text
                break

        logger.debug("LLM (%d chars): %r", len(text), text)
        return text

    except Exception as exc:
        logger.exception("LLM error: %s", exc)
        # return "One moment, let me connect you with our staff."
        return "I'm sorry, I ran into a technical issue. Let me connect you with our staff."