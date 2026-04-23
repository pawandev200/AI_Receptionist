"""
Call Controller / Session Registry.

Maintains a dict of active CallSessions keyed by call_sid.
Each session is fully isolated — no shared state between calls.
All call state lives in-process (no Redis); sessions are
created on WebSocket connect and destroyed on disconnect.

Design choice: in-process state is fine for a single-worker
demo. For production horizontal scaling, session state would
move to Redis so any worker can handle any call.
"""
import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field

from app.agents.receptionist import ReceptionistAgent
from app.config import settings
from app.services.deepgram_svc import DeepgramStream

logger = logging.getLogger(__name__)


@dataclass
class CallSession:
    """
    Encapsulates all per-call mutable state.

    Lifecycle:
      created → deepgram_started → active (turns) → ended
    """
    call_sid: str
    clinic_id: str
    caller_number: str
    stream_sid: str = ""                            # set after Twilio <Start> event

    # Transcript queue bridges Deepgram's thread → asyncio event loop
    transcript_queue: asyncio.Queue = field(default_factory=asyncio.Queue)

    # Guards against processing two transcripts simultaneously
    is_processing: bool = False

    # True while we are streaming TTS audio back to the caller
    is_speaking: bool = False

    # Built up across the call; written to DB on end
    full_transcript: list[str] = field(default_factory=list)

    # Timing
    started_at: float = field(default_factory=time.time)

    # Set by the WebSocket handler; gives Deepgram callbacks access to the loop
    loop: asyncio.AbstractEventLoop | None = None

    # Instantiated after clinic data is loaded
    agent: ReceptionistAgent | None = None
    deepgram: DeepgramStream | None = None

    # Internal DB UUID (set when call row is created)
    db_call_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def duration_s(self) -> int:
        return int(time.time() - self.started_at)


class CallController:
    """
    Singleton registry of all active sessions.
    Thread-safe for reads; writes serialised through asyncio.
    """

    def __init__(self):
        self._sessions: dict[str, CallSession] = {}

    def create(
        self,
        call_sid: str,
        clinic_id: str,
        caller_number: str,
        clinic_data: dict,
        loop: asyncio.AbstractEventLoop,
    ) -> CallSession:
        session = CallSession(
            call_sid=call_sid,
            clinic_id=clinic_id,
            caller_number=caller_number,
            loop=loop,
        )
        session.agent = ReceptionistAgent(clinic_data)

        def _on_transcript(text: str) -> None:
            session.transcript_queue.put_nowait(text)
            session.full_transcript.append(f"Patient: {text}")

        def _on_speech_started() -> None:
            # Signal that the patient started speaking (barge-in)
            session.transcript_queue.put_nowait("__SPEECH_STARTED__")

        session.deepgram = DeepgramStream(
            loop=loop,
            on_transcript=_on_transcript,
            on_speech_started=_on_speech_started,
        )

        self._sessions[call_sid] = session
        logger.info("Session created for call_sid=%s", call_sid)
        return session

    def get(self, call_sid: str) -> CallSession | None:
        return self._sessions.get(call_sid)

    def remove(self, call_sid: str) -> CallSession | None:
        session = self._sessions.pop(call_sid, None)
        if session:
            logger.info("Session removed for call_sid=%s (duration=%ds)",
                        call_sid, session.duration_s)
        return session

    def active_count(self) -> int:
        return len(self._sessions)

    def list_active(self) -> list[dict]:
        return [
            {
                "call_sid": s.call_sid,
                "clinic_id": s.clinic_id,
                "caller_number": s.caller_number,
                "duration_s": s.duration_s,
                "is_speaking": s.is_speaking,
                "transcript_preview": s.full_transcript[-1] if s.full_transcript else "",
            }
            for s in self._sessions.values()
        ]


# Global singleton — imported by webhooks and dashboard routes
call_controller = CallController()
