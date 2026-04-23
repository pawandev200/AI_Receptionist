"""
AI Receptionist Agent — ultra-brief voice responses.

System prompt enforces 1-sentence maximum per turn.
LLM is used only for booking flows; all FAQ intents are deterministic.
"""
import logging
from dataclasses import dataclass, field
from datetime import datetime

from app.core.intent_router import Intent, classify
from app.services import llm_svc

logger = logging.getLogger(__name__)


@dataclass
class ConversationTurn:
    role: str
    content: str


@dataclass
class AppointmentCapture:
    patient_name: str | None = None
    phone: str | None = None
    dob: str | None = None
    reason: str | None = None
    preferred_time: str | None = None
    insurance_name: str | None = None
    appointment_confirmed: bool = False


@dataclass
class AgentState:
    current_intent: Intent = Intent.GREETING
    history: list[ConversationTurn] = field(default_factory=list)
    appointment: AppointmentCapture = field(default_factory=AppointmentCapture)
    needs_human: bool = False
    is_emergency: bool = False
    booking_in_progress: bool = False


class ReceptionistAgent:
    """One instance per active call. No shared state."""

    def __init__(self, clinic_data: dict):
        self.clinic = clinic_data
        self.state = AgentState()
        self._system_prompt = self._build_system_prompt()

    async def process_turn(self, transcript: str) -> str:
        logger.info("Turn [%s]: %r", "user", transcript)
        self.state.history.append(ConversationTurn("user", transcript))

        # Deterministic fast path
        result = classify(transcript)
        if result.is_deterministic:
            response = self._handle_deterministic(result.intent)
            if response:
                self.state.history.append(ConversationTurn("assistant", response))
                self.state.current_intent = result.intent
                return response

        # LLM path for booking and ambiguous intents
        response = await self._llm_turn(transcript)
        self.state.history.append(ConversationTurn("assistant", response))
        return response

    def get_greeting(self) -> str:
        return f"Thanks for calling {self.clinic['name']}, how can I help?"

    def get_structured_output(self) -> dict:
        a = self.state.appointment
        return {
            "patient_name":          a.patient_name,
            "phone":                 a.phone,
            "dob":                   a.dob,
            "reason":                a.reason,
            "preferred_time":        a.preferred_time,
            "insurance_name":        a.insurance_name,
            "appointment_confirmed": a.appointment_confirmed,
            "intent":                self.state.current_intent.value,
            "needs_human":           self.state.needs_human,
            "is_emergency":          self.state.is_emergency,
        }

    # ─── Deterministic handlers ───────────────────────────────────────────────

    def _handle_deterministic(self, intent: Intent) -> str | None:
        if intent == Intent.BUSINESS_HOURS:
            return f"We're open {self.clinic['business_hours']}."

        if intent == Intent.LOCATION:
            return f"We're at {self.clinic['address']}."

        if intent == Intent.INSURANCE:
            return f"We accept {self.clinic['accepted_insurance']}."

        if intent == Intent.EMERGENCY:
            self.state.is_emergency = True
            self.state.needs_human = True
            return "That sounds urgent — I'm connecting you with our team now."

        if intent == Intent.SPEAK_TO_HUMAN:
            self.state.needs_human = True
            return "Sure, one moment."

        return None

    # ─── LLM path ─────────────────────────────────────────────────────────────

    async def _llm_turn(self, transcript: str) -> str:
        messages = [
            {"role": t.role, "content": t.content}
            for t in self.state.history
        ]
        response = await llm_svc.get_response(messages, self._system_prompt)
        self._extract_data(transcript)
        return response

    def _extract_data(self, user_text: str) -> None:
        """Extract appointment fields from user speech."""
        a = self.state.appointment
        lower = user_text.lower()

        # Name — "my name is X" or "I'm X" or "this is X"
        for phrase in ["my name is ", "i'm ", "i am ", "this is "]:
            if phrase in lower:
                after = lower.split(phrase, 1)[1].strip()
                word = after.split()[0].capitalize() if after.split() else None
                if word and len(word) > 1:
                    a.patient_name = word
                    break

        # Reason for visit
        dental_keywords = [
            "cleaning", "checkup", "cavity", "crown", "pain", "toothache",
            "extraction", "whitening", "filling", "exam", "braces", "implant",
            "root canal", "sensitive", "bleeding", "broken", "chipped",
        ]
        if any(w in lower for w in dental_keywords):
            a.reason = user_text.strip()

        # Preferred time — broad catch
        time_keywords = [
            "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
            "sunday", "morning", "afternoon", "evening", "tomorrow", "today",
            "next week", "this week", "next month", "january", "february",
            "march", "april", "may", "june", "july", "august", "september",
            "october", "november", "december", "am", "pm", "o'clock",
            "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12",
        ]
        if any(w in lower for w in time_keywords):
            a.preferred_time = user_text.strip()

        # Phone number — any 10+ digit sequence
        import re
        digits = re.sub(r'\D', '', user_text)
        if len(digits) >= 10:
            a.phone = digits[-10:]  # take last 10 digits

        # Insurance
        insurers = [
            "delta dental", "cigna", "aetna", "bluecross", "blue cross",
            "metlife", "united", "humana", "guardian", "principal",
        ]
        for ins in insurers:
            if ins in lower:
                a.insurance_name = ins.title()
                break

        # Mark booking in progress
        booking_words = ["book", "schedule", "appointment", "make an appointment", "set up"]
        if any(w in lower for w in booking_words):
            self.state.booking_in_progress = True
            self.state.current_intent = Intent.BOOK_APPOINTMENT

        # Confirm if we have enough to complete booking
        if (a.patient_name and a.preferred_time and
                self.state.booking_in_progress and not a.appointment_confirmed):
            a.appointment_confirmed = True

    # ─── System prompt ────────────────────────────────────────────────────────

    def _build_system_prompt(self) -> str:
        return f"""You are the AI receptionist for {self.clinic['name']}, a dental clinic. You answer calls.

CLINIC:
- Hours: {self.clinic['business_hours']}
- Address: {self.clinic['address']}
- Insurance: {self.clinic['accepted_insurance']}

STRICT RULES — READ CAREFULLY:
1. MAXIMUM 1 SHORT SENTENCE per response. Never more. This is a phone call.
2. Ask ONE thing at a time. Never ask multiple questions in one turn.
3. Booking flow — ask in this exact order, one per turn:
   - "What's your name?"
   - "What day and time works for you?"
   - "What's the reason for your visit?"
   - "Great, I've noted your request. Our team will confirm shortly."
4. For hours/address/insurance — answer in one sentence, stop.
5. Never say "certainly", "absolutely", "of course", "great question", or any filler.
6. Never repeat back what the patient said.
7. If you don't know something — say "Our staff will confirm that."
8. Numbers only: do not spell out phone numbers or dates.

CURRENT DATE/TIME: {datetime.now().strftime('%A %B %d %Y %I:%M %p')}"""