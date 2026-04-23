"""
Deterministic intent router.

Checks incoming transcript against keyword rules before touching
the LLM. The LLM is gated — it only fires when deterministic
handlers cannot classify the intent.

Design rationale:
  - Latency: keyword match < 1ms vs LLM ~200ms
  - Cost: zero LLM tokens for common intents
  - Reliability: deterministic == no hallucination risk for FAQs

Tradeoff: keyword rules require maintenance as new phrasings
emerge. Production solution would add an embeddings-based
classifier. For MVP, keyword matching handles 60–70% of calls.
"""
import re
from dataclasses import dataclass
from enum import Enum


class Intent(str, Enum):
    GREETING = "greeting"
    BOOK_APPOINTMENT = "book_appointment"
    CANCEL_APPOINTMENT = "cancel_appointment"
    RESCHEDULE = "reschedule"
    BUSINESS_HOURS = "business_hours"
    LOCATION = "location"
    INSURANCE = "insurance"
    EMERGENCY = "emergency"
    SPEAK_TO_HUMAN = "speak_to_human"
    UNKNOWN = "unknown"


@dataclass
class IntentResult:
    intent: Intent
    confidence: float        # 1.0 = deterministic, <1.0 = probabilistic
    is_deterministic: bool   # True = no LLM needed


_RULES: list[tuple[Intent, list[str]]] = [
    (Intent.BOOK_APPOINTMENT,   ["book", "schedule", "appointment", "make an appointment",
                                  "set up", "come in", "visit", "see the doctor"]),
    (Intent.CANCEL_APPOINTMENT, ["cancel", "cancellation", "won't be able to make it",
                                  "can't come"]),
    (Intent.RESCHEDULE,         ["reschedule", "change my appointment", "move my appointment",
                                  "different time", "another time"]),
    (Intent.BUSINESS_HOURS,     ["hours", "open", "close", "when are you", "what time",
                                  "operating hours", "office hours"]),
    (Intent.LOCATION,           ["where", "address", "location", "directions", "find you",
                                  "office at"]),
    (Intent.INSURANCE,          ["insurance", "accept", "coverage", "in-network",
                                  "delta dental", "cigna", "aetna", "bluecross"]),
    (Intent.EMERGENCY,          ["emergency", "severe pain", "broken tooth", "knocked out",
                                  "swollen", "abscess", "bleeding won't stop"]),
    (Intent.SPEAK_TO_HUMAN,     ["speak to someone", "talk to a person", "human",
                                  "receptionist", "representative", "real person",
                                  "transfer", "connect me"]),
    (Intent.GREETING,           ["hello", "hi", "hey", "good morning", "good afternoon",
                                  "good evening"]),
]

# Pre-compile patterns for speed
_COMPILED: list[tuple[Intent, re.Pattern]] = [
    (intent, re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE))
    for intent, keywords in _RULES
]


def classify(transcript: str) -> IntentResult:
    """
    Fast deterministic classification.

    Returns IntentResult with is_deterministic=False for UNKNOWN,
    signalling the caller to escalate to the LLM.
    """
    text = transcript.strip().lower()

    for intent, pattern in _COMPILED:
        if pattern.search(text):
            return IntentResult(
                intent=intent,
                confidence=1.0,
                is_deterministic=True,
            )

    return IntentResult(
        intent=Intent.UNKNOWN,
        confidence=0.0,
        is_deterministic=False,  # caller must use LLM
    )
